package {
import flash.utils.getDefinitionByName;
import flash.utils.ByteArray;
import flash.utils.setTimeout;
import flash.utils.clearTimeout;
import flash.events.MouseEvent;
import flash.display.DisplayObject;
import flash.display.Stage;

// Genuine recorded local ranked matches, including ordered team slots. Native playback reads the original
// typed action and post-action state, never re-rolls damage or grants prizes.
public class LocalArenaReplay {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const MOB:String="net.battleMechsMulti.mobiles.";
    private static const SLOTS:Array=["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","drone","shield","teleport","charge","harpoon","kit1","kit2","kit3","kit4","kit5","kit6","module1","module2","module3","module4","module5","module6","module7","module8","perk"];
    private static const VALUES:Array=["AP","HP","heat","energy","bullets","rockets","step","resist1","resist2","resist3","mechID"];
    private static const ACTIONS:Array=["fireWeapon","moveMechToStep","shutDown","activateDrone","deactivateDrone","activateShield","deactivateShield","teleport","charge","harpoon","switchMech"];
    private static const MAX_ACTIONS:uint=400;
    private static const MAX_RECORD_BYTES:uint=65536,MAX_TOTAL_BYTES:uint=262144,MAX_REPLAYS:uint=6;
    private static var record:Object, failed:uint=0, backup:Object;
    private static var playbackStarter:int=1;
    private static var playbackEntry:Object,playbackStore:Object,playbackRecord:Object;
    private static var playing:Boolean=false,started:Boolean=false,closing:Boolean=false,knownRanks:Boolean=false;
    private static var generation:uint=0,watchdog:uint=0,vsScreen:Object;
    private static var cancelStage:Stage,cancelArea:DisplayObject;
    private static var cancelPress:Boolean=false;
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object{return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function C(n:String):Class{return getDefinitionByName(MOB+n) as Class;}
    private static function finite(v:*,min:Number=-1000000,max:Number=1000000):Boolean{return v is Number && isFinite(Number(v))&&v>=min&&v<=max;}
    private static function guest(dm:Object):Boolean {
        return dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.guestSharedObject&&dm.myProfile&&
            (dm.gameType==1||dm.gameType==2)&&!LocalArenaMatch.active&&!LocalCampaignResume.pending(dm)&&
            !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()&&!screens().isBattleOpened();
    }
    public static function isPlaying():Boolean{return playing&&data().gameType==4;}
    public static function hasRecordedRanks():Boolean{return isPlaying()&&knownRanks;}
    private static function recordedRanks(r:Object):Boolean {
        return finite(r.progress1,1,125)&&finite(r.progress2,1,125)&&r.progress1==int(r.progress1)&&r.progress2==int(r.progress2);
    }
    private static function bytes(r:Object):uint {var b:ByteArray=new ByteArray();b.writeUTFBytes(JSON.stringify(r));return b.length;}
    private static function copyStatus(t:Object,n:int,map:int,count:int):Object {
        var st:Object=t.get_replayStatus(n),r:Object={};
        for each(var k:String in VALUES){if(!finite(st[k]))throw Error("Invalid replay state");r[k]=Number(st[k]);}
        r.drone=Boolean(st.drone);r.shield=Boolean(st.shield);
        if(!validStatus(r,map,count))throw Error("Invalid replay coordinates");return r;
    }
    private static function validStatus(s:Object,map:int,count:int):Boolean {
        if(!s)return false;
        for each(var k:String in VALUES)if(!finite(s[k]))return false;
        return s.mechID==int(s.mechID)&&s.mechID>=1&&s.mechID<=count&&s.step==int(s.step)&&s.step>=0&&s.step<map&&s.drone is Boolean&&s.shield is Boolean;
    }
    private static function structure(dm:Object,b:Object,pid:int,position:int):Object {
        // Native battle position, not the original inventory slot: pick order is retained.
        var m:Object=b.getMechStructure(pid,position),p:Object={};
        for each(var k:String in SLOTS){
            if(!m.hasOwnProperty(k)||!m[k])continue;
            var item:Object=dm.getPlayerItemData(pid,m[k]);
            if(!item||!dm.itemsDB[item.itemID])throw Error("Missing recorded gear");
            p[k]={id:uint(item.itemID),color:uint(item.colorID)};
        }
        if(!validGear(dm,p))throw Error("Invalid recorded gear");
        return p;
    }
    private static function countFor(r:Object):int {
        if(r.v==1)return 1;
        if(r.v==2&&(r.count==2||r.count==3))return int(r.count);
        return 0;
    }
    private static function gearFor(r:Object,player:int,position:int):Object {
        var gear:Object=r["gear"+player];
        return r.v==1?gear:(gear is Array&&position>=1&&position<=gear.length?gear[position-1]:null);
    }
    private static function captureGear(dm:Object,b:Object,pid:int,count:int):Object {
        if(count==1)return structure(dm,b,pid,1);
        var team:Array=[];
        for(var position:int=1;position<=count;position++)team.push(structure(dm,b,pid,position));
        return team;
    }
    private static function validGear(dm:Object,g:Object):Boolean {
        if(!g||!g.torso||!g.leg)return false;
        for(var k:String in g){
            if(SLOTS.indexOf(k)<0||!g[k]||!finite(g[k].id,1,2147483647)||!finite(g[k].color,0,100000))return false;
            var it:Object=dm.itemsDB[g[k].id];
            if(!it||String(it.type)!=k.replace(/[0-9]+$/, ""))return false;
        }
        return true;
    }
    private static function skillList(dm:Object,p:Object):Array {
        var a:Array=[],table:Array=dm.playerSkillsManager.skillsData as Array;
        if(!table||table.length!=24)throw Error("Missing skill table");
        if(p.skills&&p.skills.length>24)throw Error("Invalid skills");
        for(var i:int=0;i<24;i++) {
            var v:Number=p.skills&&p.skills[i]!=null?Number(p.skills[i]):0;
            if(!finite(v,0,table[i].levelsTotal)||v!=Math.floor(v))throw Error("Invalid skills");a.push(v);
        }
        return a;
    }
    // Native battle report initialization after both actual mechs are built.
    public static function start(b:Object,t:Object):void {
        var dm:Object=data(),id:uint=LocalArenaMatch.replayCaptureID();
        if(!id||failed==id)return;
        if(record&&record.id==id){failed=id;record=null;return;} // a reset invalidates prior events
        try {
            var map:int=dm.battleData.map.stepsTotal,count:int=dm.battleMechsPerPlayer;
            if(map<2||map>30||count<1||count>3)throw Error("Unsupported replay map");
            for(var key:String in dm.battle_floorBuffsData)throw Error("Unsupported floor buffs");
            var p:Object=dm["player"+dm.player1PlayerID+"Profile"],q:Object=dm["player"+dm.player2PlayerID+"Profile"];
            var starter:int=LocalArenaMatch.replayOpeningPlayer();
            if(!starter||dm.battleData.startingPlayer!=starter)throw Error("Invalid ranked opening");
            record={startingPlayer:starter,v:count==1?1:2,count:count,id:id,map:map,background:int(dm.battle_backgroundID),name1:String(p.playerName),name2:String(q.playerName),
                level1:int(p.level),level2:int(q.level),progress1:int(p.ladderProgress),progress2:int(q.ladderProgress),skills1:skillList(dm,p),skills2:skillList(dm,q),
                gear1:captureGear(dm,b,dm.player1PlayerID,count),gear2:captureGear(dm,b,dm.player2PlayerID,count),
                actions:[],status1:[copyStatus(t,1,map,count)],status2:[copyStatus(t,2,map,count)],turns:0};
            if(!recordedRanks(record))throw Error("Invalid recorded ladder progress");
        }catch(e:Error){record=null;failed=id;trace("Arena replay start: "+e.message);}
    }
    // Called at the same native report seam as getReplayString, after the
    // engine assigns playerNumber and before it clears special abilities.
    public static function action(a:Object,t:Object,abilities:Array,turn:Number):void {
        var id:uint=LocalArenaMatch.replayCaptureID();
        if(!id||failed==id||!record||record.id!=id)return;
        try {
            if(record.actions.length>=MAX_ACTIONS||ACTIONS.indexOf(a.actionName)<0)throw Error("Unsupported replay action");
            var x:Object={name:String(a.actionName),player:int(a.playerNumber),equipmentType:String(a.equipmentType),equipmentID:uint(a.equipmentID),motion:String(a.motionType),abilities:abilities.concat()};
            var count:int=countFor(record),s1:Object=copyStatus(t,1,record.map,count),s2:Object=copyStatus(t,2,record.map,count);
            if(x.name=="switchMech")x.mechID=uint(a.mechID);
            if(!validAction(x,record,x.player==1?s1:s2))throw Error("Invalid replay action");
            record.actions.push(x);record.status1.push(s1);record.status2.push(s2);
            record.turns=int(turn);
            // Avoid serializing long replays at every frame; enforce hard
            // byte and retention limits at capture completion.
            if(record.actions.length%32==0&&bytes(record)>MAX_RECORD_BYTES)throw Error("Replay too large");
        }catch(e:Error){record=null;failed=id;trace("Arena replay action: "+e.message);}
    }
    private static function validAction(a:Object,r:Object,actor:Object):Boolean {
        if(!a||ACTIONS.indexOf(a.name)<0||(a.player!=1&&a.player!=2)||!(a.abilities is Array)||a.abilities.length>32)return false;
        for each(var ability:* in a.abilities)if(!(ability is String)||String(ability).length>12)return false;
        if(!actor)return false;
        var gear:Object=gearFor(r,int(a.player),int(actor.mechID));if(!gear)return false;
        if(a.name=="switchMech")return countFor(r)>1&&finite(a.mechID,1,countFor(r))&&a.mechID==actor.mechID;
        if(a.name=="fireWeapon"){
            if(["sideWeapon","topWeapon","drone","leg"].indexOf(a.equipmentType)<0||!finite(a.equipmentID,0,4))return false;
            var k:String=a.equipmentType+(a.equipmentID>0?String(a.equipmentID):"");
            if(!gear[k])return false;
        }
        if(a.name=="moveMechToStep"&&a.motion!="walk"&&a.motion!="jump")return false;
        if(["teleport","charge","harpoon"].indexOf(a.name)>=0&&!gear[a.name])return false;
        return true;
    }
    private static function valid(dm:Object,r:Object,id:uint,result:String):Boolean {
        if(!r||!countFor(r)||r.id!=id||!finite(r.map,2,30)||!finite(r.background,1,8)||!finite(r.turns,1,1000)||
           !(r.name1 is String)||!(r.name2 is String)||r.name1.length>100||r.name2.length>100||!finite(r.level1,1,250)||!finite(r.level2,1,250)||
           !(r.actions is Array)||r.actions.length<2||r.actions.length>MAX_ACTIONS)return false;
        if((r.hasOwnProperty("progress1")||r.hasOwnProperty("progress2"))&&!recordedRanks(r))return false;
        var table:Array=dm.playerSkillsManager.skillsData as Array;if(!table||table.length!=24)return false;
        for each(var skills:Array in [r.skills1,r.skills2]){if(!skills||skills.length!=24)return false;for(var k:int=0;k<24;k++)if(!finite(skills[k],0,table[k].levelsTotal)||skills[k]!=Math.floor(skills[k]))return false;}
        var count:int=countFor(r),player:int,position:int;
        for(player=1;player<=2;player++) {
            var gear:Object=r["gear"+player];
            if(r.v==2&&(!(gear is Array)||gear.length!=count||!recordedRanks(r)))return false;
            for(position=1;position<=count;position++)if(!validGear(dm,gearFor(r,player,position)))return false;
        }
        for each(var status:Array in [r.status1,r.status2]){
            if(!status||status.length!=r.actions.length+1)return false;
            for each(var s:Object in status)if(!validStatus(s,r.map,count))return false;
            if(status[0].HP<=0||status[0].mechID!=1)return false;
        }
        if(r.hasOwnProperty("startingPlayer")&&(r.startingPlayer!==1&&r.startingPlayer!==2||
           r.status1[0].AP!=(r.startingPlayer==1?1:2)||r.status2[0].AP!=(r.startingPlayer==2?1:2)))return false;
        // Native PvE and replay both automatically spawn the first surviving
        // slot after destruction. Only accept that actual recorded sequence.
        // Voluntary switchMech uses its original action's exact battle index.
        var dead:Array=[null,{},{}],destroyed:Array=[0,0,0];
        for(var i:int=1;i<=r.actions.length;i++) {
            var a:Object=r.actions[i-1];if(!a||(a.player!=1&&a.player!=2)||!validAction(a,r,r["status"+a.player][i]))return false;
            for(player=1;player<=2;player++){
                var previous:Object=r["status"+player][i-1],next:Object=r["status"+player][i];
                var expected:int=int(previous.mechID);
                if(previous.HP<=0){
                    expected=0;
                    for(position=1;position<=count;position++)if(!dead[player][position]){expected=position;break;}
                    if(!expected)return false; // no actions after last destruction
                }
                if(a.name=="switchMech"&&a.player==player){
                    if(a.mechID==expected||dead[player][a.mechID])return false;
                    expected=int(a.mechID);
                }
                if(next.mechID!=expected||dead[player][next.mechID])return false;
                if(next.HP<=0){dead[player][next.mechID]=true;destroyed[player]++;}
            }
        }
        var last:int=r.actions.length;
        return result=="win"?r.status1[last].HP>0&&destroyed[1]<count&&destroyed[2]==count:
            result=="loss"&&r.status2[last].HP>0&&destroyed[1]==count&&destroyed[2]<count;
    }
    // Stored in the same ranked settlement transaction, never separately.
    public static function complete(dm:Object,id:uint,result:String):Object {
        try {if(record&&record.id==id&&failed!=id&&valid(dm,record,id,result)&&bytes(record)<=MAX_RECORD_BYTES)return record;}
        catch(e:Error){trace("Arena replay rejected: "+e.message);}
        return null;
    }
    // Called after ranked settlement appends the real history entry and
    // before its existing atomic guest flush. Replay failure never fails loot.
    private static function matchingOpening(h:Object,r:Object):Boolean {
        return h.hasOwnProperty("startingPlayer")==r.hasOwnProperty("startingPlayer")&&
            (!h.hasOwnProperty("startingPlayer")||h.startingPlayer===r.startingPlayer);
    }
    public static function attach(dm:Object,state:Object,id:uint,result:String):void {
        try {
            var r:Object=complete(dm,id,result),history:Array=state.history as Array;
            if(!r||!history||!history.length||history[history.length-1].id!=id||!matchingOpening(history[history.length-1],r))return;
            history[history.length-1].replay=r;
            var total:uint=0,count:uint=0;
            for(var i:int=history.length-1;i>=0;i--)if(history[i]&&history[i].replay) {
                try {
                    var size:uint=bytes(history[i].replay);
                    if(size>MAX_RECORD_BYTES||count>=MAX_REPLAYS||total+size>MAX_TOTAL_BYTES){delete history[i].replay;delete history[i].replayWatched;}
                    else {total+=size;count++;}
                }catch(invalid:Error){delete history[i].replay;delete history[i].replayWatched;}
            }
        }catch(e:Error){trace("Arena replay retention",e.message);}
        finally {record=null;}
    }
    private static function typedStatus(s:Object):Object {
        var T:Class=C("BMReplayStatus"),o:Object=new T();
        for each(var k:String in VALUES)o[k]=s[k];o.drone=s.drone;o.shield=s.shield;return o;
    }
    private static function typedGear(dm:Object,s:Object,n:int):Object {
        var T:Class=C("BMMechStructure"),o:Object=new T("itemID");o.initialize(n,1);
        for(var k:String in s){
            o[k]=s[k].id;
            if(o.hasOwnProperty(k+"_colorID")){
                var color:uint=uint(s[k].color);
                // The live local owner uses native power coloring when the
                // recorded optional paint is zero. Native replay is explicit
                // colorID mode. Reproduce the exact earned item-stage color
                // on owner previews and playback, without editing the record.
                if(n==1&&color==0)color=uint(dm.getItemIDPowerColorID(int(s[k].id)));
                o[k+"_colorID"]=color;
            }
        }
        return o;
    }
    private static function typed(dm:Object,h:Object):Object {
        var r:Object=h.replay,T:Class=C("BMReplayData"),A:Class=C("BMReplayAction"),o:Object=new T();
        o.replayID=h.id;o.tsCreated=h.at;o.playerID1=dm.userID;o.playerID2=dm.LOCAL_OPPONENT_ID;
        o.watched=LocalArenaReplayWatched.isWatched(h);
        if(o.playerID2==o.playerID1)o.playerID2=dm.REPLAY_PLAYER2_ID;
        // Native unpackReplay interprets level1/2 as ladder progress, not XP level.
        // Legacy local records did not capture progress; keep their replay
        // playable but hide both unknown rank badges rather than inventing ranks.
        o.playerName1=r.name1;o.playerName2=LocalArenaLeague.replayNick(h.opponent,r.name2);o.level1=recordedRanks(r)?r.progress1:1;o.level2=recordedRanks(r)?r.progress2:1;o.flag1="";o.flag2="";
        o.battleMechsPerPlayer=countFor(r);o.mapStepsTotal=r.map;o.numberOfTurns=r.turns;o.quitPlayerID=-1;
        o.wonPlayerID=h.result=="win"?o.playerID1:o.playerID2;
        for(var position:int=1;position<=o.battleMechsPerPlayer;position++){
            o.player1MechStructures[position]=typedGear(dm,gearFor(r,1,position),1);o.player2MechStructures[position]=typedGear(dm,gearFor(r,2,position),2);
        }
        o.player1Skills=r.skills1.concat();o.player2Skills=r.skills2.concat();
        for each(var x:Object in r.actions){var a:Object=new A();a.playerNumber=x.player;a.actionName=x.name=="fireWeapon"?"fire":x.name;a.equipmentType=x.equipmentType;a.equipmentID=x.equipmentID;a.motionType=x.motion;a.specialAbilities=x.abilities.concat();if(x.name=="switchMech")a.mechID=x.mechID;o.actions.push(a);}
        for each(var s:Object in r.status1)o.status1.push(typedStatus(s));
        for each(s in r.status2)o.status2.push(typedStatus(s));
        return o;
    }
    private static function find(dm:Object,id:uint):Object {
        var state:Object=dm.guestSharedObject.data.mechLocalArena;
        if(!state||!(state.history is Array))return null;
        for each(var h:Object in state.history)if(h.id==id&&h.replay&&matchingOpening(h,h.replay)&&bytes(h.replay)<=MAX_RECORD_BYTES&&valid(dm,h.replay,id,h.result))return h;
        return null;
    }
    private static function list(dm:Object):void {
        dm.replaysDB_online={};var state:Object=dm.guestSharedObject.data.mechLocalArena;
        if(state&&state.history is Array)for each(var h:Object in state.history)try{
            if(h.replay&&matchingOpening(h,h.replay)&&bytes(h.replay)<=MAX_RECORD_BYTES&&valid(dm,h.replay,h.id,h.result))dm.replaysDB_online[h.id]=typed(dm,h);
        }catch(e:Error){}
        dm.replays_loaded=true;
    }
    public static function open():void {
        var dm:Object=data();
        try {if(!guest(dm)||playing)return;list(dm);screens().screenTransitionsManager.profileReplaysClicked();}
        catch(e:Error){trace("Arena replay list",e.message);}
    }
    public static function decorate(screen:Object):void {
        if(data().player1PlayerID!=data().LOCAL_PLAYER_ID)return;
        screen.btnLoadReplayByCode.disableMe();screen.btnLoadReplayByCode.mouseEnabled=false;
        screen.txtReplayCode.text="";screen.txtReplayCodeTitle.text="";
    }
    public static function localList():Boolean {return data().player1PlayerID==data().LOCAL_PLAYER_ID;}
    public static function play(id:uint):Boolean {
        var dm:Object=data();if(!localList())return false;
        if(playing)return true;
        try {
            if(!guest(dm))return true;
            var h:Object=find(dm,id);if(!h||!dm.replaysDB_online[id])throw Error("Replay unavailable");
            var own:Number=dm.LOCAL_PLAYER_ID,opponent:Number=dm.LOCAL_OPPONENT_ID;
            backup={game:dm.gameType,sub:dm.gameSubType,battle:dm.battleData,type:dm.battleType,mode:dm.battleSubType,
                background:dm.battle_backgroundID,mechs:dm.battleMechsPerPlayer,buffs:dm.battle_floorBuffsData,
                replay:dm.battle_replayData,db:dm.replaysDB,items:dm.itemsDB,speed:dm.generalSpeedRatio,
                auto:dm.userAutopilot,lastSpeed:dm.lastGeneralSpeedRatioInCampaign,lastAuto:dm.lastUserAutopilotInCampaign,
                own:own,opponent:opponent,profile1:dm["player"+own+"Profile"],profile2:dm["player"+opponent+"Profile"],
                inv1:dm["playerData"+own+"Inventory"],inv2:dm["playerData"+opponent+"Inventory"],
                pd1:dm.playersData[own],pd2:dm.playersData[opponent],counter1:dm["player"+own+"playerItemIDCounter"],counter2:dm["player"+opponent+"playerItemIDCounter"]};
            playbackStarter=h.replay.hasOwnProperty("startingPlayer")?int(h.replay.startingPlayer):1;
            playbackEntry=h;playbackStore=dm.guestSharedObject;playbackRecord=h.replay;
            playing=true;started=false;closing=false;knownRanks=recordedRanks(h.replay);generation++;
            dm.setGameTypeAndPlayers(4,5,"local replay");dm.userAutopilot=false;
            dm.battle_floorBuffsData={};dm.battleType="";dm.battleSubType="";
            // Native createMapBackgrounds advances the arena background index
            // before initializeBattleReport captures it. Recover the actual
            // rendered arena (including 1→8 wrap), for old and new records.
            dm.battle_backgroundID=h.replay.background==1?8:h.replay.background-1;
            var token:uint=generation;
            watchdog=setTimeout(function():void{if(playing&&generation==token&&!started)abort("Replay could not start");},18000);
            dm.unpackReplay(id);
        }catch(e:Error){if(playing)abort("Replay unavailable");else screens().screenConfirmation.displayCustomMessage("Replay unavailable");}
        return true;
    }
    // Native opponentFoundCloseScreen owns its normal reveal animation.
    // A canceled/late callback cannot enter another match or the guest campaign.
    public static function wrapVS(screen:Object,callback:Function):Function {
        if(!isPlaying()||callback==null)return callback;
        vsScreen=screen;var token:uint=generation;
        attachCancel(screen);
        return function():void {
            if(!isPlaying()||closing||started||token!=generation||vsScreen!==screen)return;
            try {
                data().battleData.startingPlayer=playbackStarter;
                callback();
                if(!screens().isBattleOpened())throw Error("Replay battle unavailable");
                started=true;clearTimeout(watchdog);watchdog=0;detachCancel();
                if(playbackStore===data().guestSharedObject)LocalArenaReplayWatched.mark(playbackStore,playbackEntry,playbackRecord);
            }catch(e:Error){abort("Replay could not start");}
        };
    }
    private static function attachCancel(screen:Object):void {
        detachCancel();
        try {
            cancelArea=screen.btnCancel.mouseHitArea as DisplayObject;
            cancelStage=screens().stagePointer as Stage;
            if(cancelStage&&cancelArea){cancelStage.addEventListener(MouseEvent.MOUSE_DOWN,onCancelDown,true,1000);cancelStage.addEventListener(MouseEvent.MOUSE_UP,onCancelUp,true,1000);}
        }catch(e:Error){detachCancel();}
    }
    private static function detachCancel():void {
        if(cancelStage){cancelStage.removeEventListener(MouseEvent.MOUSE_DOWN,onCancelDown,true);cancelStage.removeEventListener(MouseEvent.MOUSE_UP,onCancelUp,true);}
        cancelStage=null;cancelArea=null;cancelPress=false;
    }
    private static function cancelHit(e:MouseEvent):Boolean {
        try {return isPlaying()&&!started&&!closing&&vsScreen&&vsScreen.parent&&vsScreen.btnCancel.visible&&
            vsScreen.btnCancel.buttonCore.isButtonEnabled()&&cancelArea&&cancelArea.hitTestPoint(e.stageX,e.stageY,false);}
        catch(err:Error){return false;}return false;
    }
    private static function onCancelDown(e:MouseEvent):void {cancelPress=cancelHit(e);}
    private static function onCancelUp(e:MouseEvent):void {if(cancelPress&&cancelHit(e))cancelVS(vsScreen);cancelPress=false;}
    public static function cancelVS(vs:Object):int {
        if(!isPlaying()||vs!==vsScreen)return 0;
        if(!started&&!closing){closing=true;detachCancel();var token:uint=generation;setTimeout(function():void{if(playing&&token==generation)abort("");},1);}
        return 2; // swallow the online cancel path, including duplicate taps
    }
    private static function restoreGuest():void {
        clearTimeout(watchdog);watchdog=0;detachCancel();vsScreen=null;knownRanks=false;playbackStarter=1;
        playbackEntry=null;playbackStore=null;playbackRecord=null;
        if(!backup){playing=false;started=false;closing=false;return;}
        var dm:Object=data(),s:Object=backup;backup=null;playing=false;started=false;closing=false;generation++;
        try {dm.setGameTypeAndPlayers(s.game,s.sub,"local replay return");}
        catch(e:Error){dm.gameType=s.game;dm.gameSubType=s.sub;}
        dm.player1PlayerID=s.own;dm.player2PlayerID=s.opponent;
        dm.battleData=s.battle;dm.battleType=s.type;dm.battleSubType=s.mode;dm.battle_backgroundID=s.background;dm.battleMechsPerPlayer=s.mechs;dm.battle_floorBuffsData=s.buffs;
        dm.battle_replayData=s.replay;dm.replaysDB=s.db;dm.itemsDB=s.items;
        dm.generalSpeedRatio=s.speed;dm.userAutopilot=s.auto;dm.lastGeneralSpeedRatioInCampaign=s.lastSpeed;dm.lastUserAutopilotInCampaign=s.lastAuto;
        // Replay creates separate IDs 5/6. Restore exact guest references in
        // case a native screen initializer changed any transient pointer.
        dm["player"+s.own+"Profile"]=s.profile1;dm["player"+s.opponent+"Profile"]=s.profile2;
        dm["playerData"+s.own+"Inventory"]=s.inv1;dm["playerData"+s.opponent+"Inventory"]=s.inv2;
        dm.playersData[s.own]=s.pd1;dm.playersData[s.opponent]=s.pd2;
        dm["player"+s.own+"playerItemIDCounter"]=s.counter1;dm["player"+s.opponent+"playerItemIDCounter"]=s.counter2;
    }
    private static function abort(message:String):void {
        if(!playing)return;closing=true;detachCancel();
        var sm:Object=screens(),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        try {
            if(sm.isScreenOpened(C.SCR_CONFIRMATION))sm.removeScreen(C.SCR_CONFIRMATION);
            if(sm.screenVS)sm.removeScreen(C.SCR_VS);
            if(sm.isBattleOpened())try{sm.screenBattle.cleanBattle(true);}catch(e:Error){}
            // Partial native startup can create only one of these screens.
            for each(var screen:String in [C.SCR_BATTLE_INTERFACE_TOP,C.SCR_BATTLE_INTERFACE_BOTTOM,C.SCR_BATTLE_INTERFACE_EMOTES,C.SCR_BATTLE])if(sm.isScreenOpened(screen))sm.removeScreen(screen);
        }catch(clean:Error){}
        finally {restoreGuest();}
        try {
            sm.screenBlack.unBlockOpeningScreen();
            list(data());sm.screenTransitionsManager.profileReplaysClicked(true);
            if(message!="")sm.screenConfirmation.displayCustomMessage(message);
        }catch(returnError:Error){trace("Arena replay return",returnError.message);}
    }
    public static function end(b:Object):Boolean {
        if(!isPlaying())return false;
        abort("");return true;
    }
}
}
