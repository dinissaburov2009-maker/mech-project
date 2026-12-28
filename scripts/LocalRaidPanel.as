package {
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
import flash.events.Event;
import flash.events.MouseEvent;
import flash.display.DisplayObject;
import flash.display.Stage;

// Native raid artwork; two independently validated offline map captures.
// Never starts the official Raid protocol or changes raid rewards/scores.
public class LocalRaidPanel {
    private static const MAP_PILOT:Boolean=false;
    private static const MAP_PILOT_TIER4:Boolean=false;
    private static const VISUAL_PILOT:Boolean=false;
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const MAP:String="net.battleMechsMulti.screens.missionBaseMap.";
    private static var prepared:Object;
    private static var weekly:Object;
    private static var selected:int=MAP_PILOT&&MAP_PILOT_TIER4?4:1;
    private static var pending:int=0;
    private static var problem:String="";
    private static var switching:Boolean=false;
    private static var inputScreen:Object;
    private static var inputStage:Stage;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function notice(msg:String):void {screens().screenConfirmation.displayCustomMessage(msg);}
    // Typed native preview of each exact captured group.
    private static function previewMech(dm:Object,C:Class,parts:Array):Object {
        var mech:Object=new C("itemID"), seen:Object={};
        for each(var slot:String in C.ALL_ITEMS) {
            mech[slot]=0;
            if(mech.hasOwnProperty(slot+"_colorID"))mech[slot+"_colorID"]=0;
        }
        for each(var part:Object in parts) {
            if(C.ALL_ITEMS.indexOf(part.slot)<0||seen[part.slot]||!dm.itemsDB[part.item])throw Error("Missing captured RAID part");
            seen[part.slot]=true;
            mech[part.slot]=part.item;
            if(mech.hasOwnProperty(part.slot+"_colorID"))mech[part.slot+"_colorID"]=part.color;
        }
        if(!mech.leg||!mech.torso)throw Error("Incomplete captured RAID structure");
        return mech;
    }
    // The four video-derived candidates are selectable only in an explicit LAB
    // build. Normal clients leave the original two exact captures unchanged.
    public static function visualEnabled():Boolean {return VISUAL_PILOT;}
    private static function selectableTiers():Array {return VISUAL_PILOT?[1,2,3,4,5,6]:[1,4];}
    private static function visualKey(tier:int):String {
        if(!VISUAL_PILOT)return null;
        var keys:Array=OfflineRaidVisualCandidates.keys();
        if(tier===2)return keys[0];if(tier===3)return keys[1];
        if(tier===5)return keys[2];if(tier===6)return keys[3];return null;
    }
    private static function readPending(dm:Object):int {
        var S:Class=getDefinitionByName(MAP+"BMMissionMechStats") as Class,M:Class=getDefinitionByName(MAP+"BMMissionServerToClientStats") as Class;
        // Route only a known visual scope through the independently validating
        // registry. Other/malformed scopes still fail closed in pendingTier.
        var root:Object=dm.guestSharedObject.data,r:Object=root.mechLocalRaidMapPractice;
        if(VISUAL_PILOT&&r&&r.pending&&r.pending.ticket&&r.pending.ticket.scope==="public-visual-practice"){
            var key:String=LocalRaidMapSession.pendingVisualKey(dm,S,M);
            var pn:Object=OfflineRaidVisualCandidates.review(dm,key).plan;
            if(visualKey(pn.tier+1)!==key)throw Error("Unknown saved visual Raid tier; preserve it");
            return pn.tier+1;
        }
        return LocalRaidMapSession.pendingTier(dm,S,M);
    }
    public static function prepare():void {
        var dm:Object=data();
        prepared=null;weekly=null;pending=0;problem="";
        try {
            LocalRaidMapSession.releaseAfterNativeClear(dm);
            if(!LocalRaidMapSession.selectorIdle(dm))throw Error("Finish the current mission first");
            if(LocalRaidWeeklyNativeStore.ENABLED){
                var S:Class=getDefinitionByName("net.battleMechsMulti.screens.missionBaseMap.BMMissionMechStats") as Class;
                var M:Class=getDefinitionByName("net.battleMechsMulti.screens.missionBaseMap.BMMissionServerToClientStats") as Class;
                weekly=LocalRaidMapSession.weeklyStatus(dm,S,M);selected=weekly.tier+1;pending=weekly.pending?selected:0;
                var rd:Object=dm.raidData;
                if(weekly.canStart||weekly.pending){
                    var weeklyKey:String=visualKey(selected);
                    if(weeklyKey)prepareVisual(dm,weeklyKey);else preparePilot(dm);
                }else{rd.previewEnemiesCount=[];rd.previewMechStructures=[];}
                rd.day=weekly.day+1;rd.currentLevel=weekly.tier;rd.currentLevelHighestScore=weekly.best[weekly.tier];
                rd.missionStatus=weekly.best[weekly.tier]>0?"v":"x";rd.lastRaidReward=null;
                return;
            }
            pending=readPending(dm);
            if(pending)selected=pending;
            var key:String=visualKey(selected);
            if(key)prepareVisual(dm,key);else preparePilot(dm);
        }catch(e:Error){
            // Native preview initializer reads array.length even on an empty
            // panel. No saved state is touched, including malformed records.
            if(dm&&dm.raidData&&LocalRaidMapSession.selectorIdle(dm)){
                dm.raidData.previewEnemiesCount=[];dm.raidData.previewMechStructures=[];
            }
            problem=e.message;trace("Offline map practice unavailable: "+problem);
        }
    }
    private static function preparePilot(dm:Object):void {
        var row:Object=selected===4?OfflineRaid.snapshot():OfflineRaid468.snapshot(),rd:Object=dm.raidData;
        var pn:Object=LocalRaidMapPlan.build(row),C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMMechStructure") as Class;
        var counts:Array=[],structs:Array=[];
        for each(var roster:Object in row.rosters){
            if(roster.mapCount==0)continue;
            if(roster.members.length!=row.mechsPerPlayer)throw Error("Captured RAID team size mismatch");
            counts.push(roster.mapCount);
            for each(var member:Array in roster.members)structs.push(previewMech(dm,C,member));
        }
        if(counts.length!=3||structs.length!=counts.length*pn.team||pn.raidID!==(selected===4?467:468))throw Error("Incomplete captured map preview");
        rd.day=row.raidDay;rd.currentLevel=row.currentLevel;rd.attemptedLevel=-1;
        rd.currentLevelHighestScore=0;rd.missionStatus="x";rd.themeID=row.mapLayout.themeID;
        rd.layout=row.mapLayout.layout.layout;rd.mechsPerPlayer=row.mechsPerPlayer;rd.lastRaidReward=null;
        rd.previewEnemiesCount=counts;rd.previewMechStructures=structs;prepared=row;
    }
    private static function prepareVisual(dm:Object,key:String):void {
        var pn:Object=OfflineRaidVisualCandidates.review(dm,key).plan,rd:Object=dm.raidData;
        if(!VISUAL_PILOT||pn.tier+1!==selected||pn.captureEquivalent!==false||pn.activatable!==false)throw Error("Invalid visual LAB preview");
        var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMMechStructure") as Class;
        var counts:Array=[],structs:Array=[];
        for each(var role:String in ["jeep","tank","mech","boss"]){
            var count:int=0,memberGroup:Array=null;
            for each(var cell:int in pn.required){
                var enc:Object=LocalRaidMapPlan.encounter(pn,cell,role);
                if(enc){count++;if(memberGroup===null)memberGroup=enc.members;}
            }
            if(count){
                if(!memberGroup||memberGroup.length!==pn.team)throw Error("Visual Raid preview roster mismatch");
                counts.push(count);for each(var member:Array in memberGroup)structs.push(previewMech(dm,C,member));
            }
        }
        if(counts.length!==3||structs.length!==counts.length*pn.team)throw Error("Incomplete visual Raid preview");
        rd.day=pn.tier+1;rd.currentLevel=pn.tier;rd.attemptedLevel=-1;
        rd.currentLevelHighestScore=0;rd.missionStatus="x";rd.themeID=pn.theme;
        rd.layout=pn.layout;rd.mechsPerPlayer=pn.team;rd.lastRaidReward=null;
        rd.previewEnemiesCount=counts;rd.previewMechStructures=structs;
        prepared={visual:true,key:key,plan:pn};
    }
    public static function decorate(screen:Object):void {
        screen.btnMechBuilds.visible=false;
        screen.btnBattle_short.visible=false;
        screen.btnBattle2v2And3v3.visible=false;
        screen.btnBattle2v2And3v3_short.visible=false;
        screen.btnBattle.visible=true;
        screen.btnBattle.text=prepared?(pending?"Resume Map":"Map Practice"):"Unavailable";
        if(prepared)screen.btnBattle.enableMe();else screen.btnBattle.disableMe();
        attachPracticeInput(screen);
        screen.txtPlayerCurrentDay.text="OFFLINE PRACTICE";
        screen.txtScore.visible=true;
        screen.txtScore.text=prepared?(pending?"Saved map • Tier "+selected:VISUAL_PILOT?"Tap Tier 1–6":"Tap Tier 1 or 4"):"Saved/current activity unavailable";
        screen.txtTimeLeftTitle.text=prepared?(prepared.visual?(prepared.plan.team+"v"+prepared.plan.team+" • "+prepared.plan.required.length+" groups (LAB)"):(selected===4?"2v2 • 5 groups":"1v1 • 3 groups")):"Practice locked";
        screen.mcTimer.visible=false;
        screen.txtRewards.text="No raid score or rewards";
        for(var i:int=1;i<=4;i++)screen["mcReward"+i].visible=false;
        if(LocalRaidWeeklyNativeStore.ENABLED){
            screen.txtPlayerCurrentDay.text="LOCAL WEEKLY RAID";
            screen.btnBattle.text=prepared?(pending?"Resume Raid":weekly.best[weekly.tier]>0?"Replay":"Raid Battle"):"Unavailable";
            screen.txtScore.text=weekly?"Tier "+(weekly.tier+1)+" • Best "+weekly.best[weekly.tier]+" • Total "+weekly.total:(problem?problem:"Saved Raid unavailable");
            screen.txtTimeLeftTitle.text=weekly?(weekly.day<6?"Local day "+(weekly.day+1)+"/6":"Local settlement day"):"Unavailable";
            screen.txtRewards.text=weekly&&prepared&&weekly.best[weekly.tier]===0?"First clear: local base rewards":"No new first-clear reward";
            // This is the configured LOCAL potential reward, never a claim
            // receipt. Earned actual values only display at native result
            // after the exact durable commit.
            if(LocalRaidMapPilot.FIRST_CLEAR_PRESENTATION&&weekly&&prepared&&weekly.best[weekly.tier]===0){
                var preview:Object=LocalRaidFirstClearEconomy.basePreview(weekly.tier);
                if(preview&&preview.claimable===false){
                    // Native score field overlaps the reward cards. On a first clear
                    // Best is necessarily zero; preserve total in the header and
                    // reserve the lower row solely for actual reward previews.
                    screen.txtScore.visible=false;
                    screen.txtRewards.text="First clear • Total "+weekly.total;
                    var goldRow:Object=screen.mcReward1,tokenRow:Object=screen.mcReward2;
                    goldRow.text=String(preview.gold);goldRow.setIconByType("gold");goldRow.visible=true;
                    tokenRow.text=String(preview.tokens);tokenRow.setIconByType("tokens");tokenRow.visible=true;
                }
            }
            for(i=1;i<=6;i++){
                var localDay:Object=screen["mcDay"+i];
                localDay.initialize(i,weekly&&i===weekly.day+1?"current":"notCurrent",weekly&&weekly.wonDay.indexOf(i-1)>=0?"completed":weekly&&i===weekly.day+1&&prepared?"current":"locked");
            }
            return;
        }
        // The native tier strip must never present fictitious completed days.
        for(i=1;i<=6;i++){
            var day:Object=screen["mcDay"+i];
            day.initialize(i,prepared&&i===selected?"current":"notCurrent",prepared&&selectableTiers().indexOf(i)>=0&&(!pending||pending===i)?"current":"locked");
        }
    }
    // Offline native panel can render while BMIntractable's original
    // director gate swallows the touch. Capture only the visible Practice
    // button's rectangle, only on the active Raid battle panel, never modal.
    // A real native callback and this fallback cannot start two matches.
    private static function attachPracticeInput(screen:Object):void {
        detachPracticeInput();
        if(!screen||!prepared)return;
        // BMScreensManager.addScreen calls initialize BEFORE adding the
        // BMScreenRaidBattle to its layer; stage is null at that point.
        inputScreen=screen;
        inputScreen.addEventListener(Event.ADDED_TO_STAGE,added);
        inputScreen.addEventListener(Event.REMOVED_FROM_STAGE,removed);
        if(screen.stage)bindPracticeStage();
    }
    private static function added(e:Event):void {
        if(e.target===inputScreen)bindPracticeStage();
    }
    private static function bindPracticeStage():void {
        if(!inputScreen||!inputScreen.stage||inputStage)return;
        inputStage=inputScreen.stage;
        inputStage.addEventListener(MouseEvent.CLICK,onPracticeInput,true,10000);
    }
    private static function removed(e:Event):void {if(e.target===inputScreen)detachPracticeInput();}
    private static function detachPracticeInput():void {
        if(inputStage)inputStage.removeEventListener(MouseEvent.CLICK,onPracticeInput,true);
        if(inputScreen){
            inputScreen.removeEventListener(Event.ADDED_TO_STAGE,added);
            inputScreen.removeEventListener(Event.REMOVED_FROM_STAGE,removed);
        }
        inputStage=null;inputScreen=null;
    }
    private static function onPracticeInput(e:MouseEvent):void {
        try {
            var sm:Object=screens(),dm:Object=data(),screen:Object=inputScreen;
            if(!prepared||!screen||!screen.parent||!inputStage||LocalArenaMatch.active||
               dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||dm.raidData.isRaidInProgress()||
               Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()||
               sm.screenRaidBattle!==screen||!sm.isScreenOpened("screenRaidBattle")||
               sm.isScreenOpened("screenConfirmation")||sm.isScreenOpened("screenRaidClaimReward")||sm.screenBlack.isActive())return;
            if(!LocalRaidWeeklyNativeStore.ENABLED)for each(var tier:int in selectableTiers()){
                var tile:DisplayObject=screen["mcDay"+tier] as DisplayObject;
                if(tile&&tile.visible&&tile.getBounds(inputStage).contains(e.stageX,e.stageY)){
                    e.stopImmediatePropagation();
                    choose(screen,tier);return;
                }
            }
            var button:Object=screen.btnBattle;
            if(!button||!button.visible||!button.isEnabled()||
                !(button as DisplayObject).getBounds(inputStage).contains(e.stageX,e.stageY))return;
            e.stopImmediatePropagation();
            practice(screen);
        }catch(failure:Error){trace("Offline RAID practice input: "+failure.message);}
    }
    private static function choose(screen:Object,tier:int):void {
        if(switching||tier===selected||selectableTiers().indexOf(tier)<0)return;
        var dm:Object=data(),live:int=readPending(dm);
        if(live){pending=live;notice("Resume the saved Tier "+live+" map first.");return;}
        var sm:Object=screens();switching=true;
        setTimeout(function():void {
            switching=false;
            try {
                if(LocalArenaMatch.active||sm.isBattleOpened()||sm.screenRaidBattle!==screen||!sm.isScreenOpened("screenRaidBattle")||
                   sm.isScreenOpened("screenConfirmation")||sm.screenBlack.isActive()||readPending(dm)!==0)return;
                selected=tier;prepare();
                // Recreate only this native preview panel; its private enemy
                // thumbnail initializer otherwise leaves the old team's art.
                sm.removeScreen("screenRaidBattle");sm.addScreen("screenRaidBattle");
            }catch(e:Error){notice(e.message);}
        },1);
    }
    public static function refreshAfterDiscard(screen:Object):void {
        if(screen===screens().screenRaidBattle&&screens().isScreenOpened("screenRaidBattle")){
            prepare();decorate(screen);
        }
    }
    // Existing Arena lobby recovery cancels a stale local reservation on
    // restart. Raid practice enters through another screen, so it needs the
    // same local, unrewarded cancellation gate. Never clear a live match,
    // a campaign or any other save; do not touch history/rank/coins/sequence.
    private static function recoverPracticeReservation(dm:Object):void {
        var root:Object=dm.guestSharedObject.data,s:Object=root.mechLocalArena;
        if(!s||!s.pending)return;
        var oldPending:*=s.pending,id:Number=Number(oldPending),seq:Number=Number(s.sequence);
        // Early synthetic/legacy guest serialization can store an empty
        // array instead of numeric zero. It has no reservation identity.
        var emptyLegacy:Boolean=oldPending is Array&&oldPending.length==0;
        if(s.version!=1||(!emptyLegacy&&(!isFinite(id)||id!=Math.floor(id)||id<1||id>2147483647||id!=seq))||
           LocalArenaMatch.active||screens().isBattleOpened()||dm.raidData.isRaidInProgress()||
           dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.myProfile||dm.myProfile.missionID||
           dm.myProfile.mission_layout||(root.profile&&(root.profile.missionID||root.profile.mission_layout)))
            throw Error("Another local battle or mission must finish first");
        try {
            if(emptyLegacy)s.pending=0;
            else if(!LocalArena.settle(s,uint(id),"cancel"))throw Error("Invalid stale reservation");
            if(dm.guestSharedObject.flush()!="flushed")
                throw Error("Incomplete local battle recovery could not be saved");
        }catch(e:Error){
            s.pending=oldPending;try{dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
        }
    }
    public static function practice(screen:Object):void {
        if(LocalArenaMatch.active||switching)return;
        if(!prepared){notice(problem?problem:"Captured practice unavailable.");return;}
        try {
            var dm:Object=data(),sm:Object=screens();
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.guestSharedObject||sm.isBattleOpened()||sm.screenRaidBattle!==screen||
                !sm.isScreenOpened("screenRaidBattle")||sm.isScreenOpened("screenConfirmation")||sm.screenBlack.isActive()||
                Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())throw Error("Finish the current activity first");
            if(LocalRaidWeeklyNativeStore.ENABLED){recoverPracticeReservation(dm);LocalRaidMapPilot.openWeekly(screen,weekly);return;}
            var live:int=readPending(dm);
            if(live&&live!==selected)throw Error("Resume the saved Tier "+live+" map first.");
            recoverPracticeReservation(dm);
            if(VISUAL_PILOT&&prepared.visual)LocalRaidMapPilot.openVisual(screen,prepared.key);
            else LocalRaidMapPilot.open(screen,prepared);
        }catch(e:Error){notice(e.message);}
    }
    public static function leaderboard():void {
        if(LocalRaidWeeklyNativeStore.ENABLED){
            notice(weekly?"Your local weekly total: "+weekly.total+". No live leaderboard; local score and prizes use the reviewed local policy.":"No live leaderboard. Local week unavailable.");
        }else notice("Offline practice has no online leaderboard.");
    }
    public static function rules():void {
        // Original rule text remains intact; only its first-line title marks
        // this display as reference rather than a live raid promise.
        var dm:Object=data(),sm:Object=screens();
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID || !sm.isScreenOpened("screenRaidRules"))return;
        try {
            var field:Object=sm.screenRaidRules.txtRules;
            var end:int=String(field.text).search(/[\r\n]/);
            var label:String=LocalRaidWeeklyNativeStore.ENABLED?"ORIGINAL RULES REFERENCE — LOCAL CYCLE":"OFFLINE RULES REFERENCE";
            if(end<=0 || String(field.text).substr(0,end)==label)return;
            var fmt:Object=field.getTextFormat(0,1);
            field.replaceText(0,end,label);
            field.setTextFormat(fmt,0,label.length);
        } catch(e:Error) {trace("Offline raid rules label: "+e.message);}
    }
    public static function close():void {
        if(LocalArenaMatch.active)return;
        detachPracticeInput();
        screens().screenTransitionsManager.mainMenu(true);
    }
}
}
