package {
import flash.display.Sprite;
import flash.display.DisplayObjectContainer;
import flash.display.DisplayObject;
import flash.display.Stage;
import flash.events.Event;
import flash.events.TouchEvent;
import flash.events.MouseEvent;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
import flash.utils.clearTimeout;

// A local bot session uses the original offline battle engine. Its ranks and
// history are local only; it never alters the player's campaign or online stats.
public class LocalArenaMatch {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var pending:Object;
    private static var state:Object;
    private static var phase:String="";
    private static var id:uint=0;
    private static var parts:Array;
    private static var botName:String;
    private static var ranked:Boolean=true;
    private static var ghostNick:String;
    private static var overlay:Sprite; // legacy Raid Practice only
    private static var searchVS:Object;
    private static var nativeVSOpening:Boolean;
    // The mobile BMButtonCore deliberately skips its direct listeners and
    // relies on the central screen router. Only local Arena's native Back
    // receives this precise stage-coordinate fallback.
    private static var searchInputVS:Object;
    private static var searchInputStage:Stage;
    private static var searchInputArea:DisplayObject;
    private static var searchMouseArmed:Boolean;
    private static var searchTouchID:int=-1;
    private static const SEARCH_MIN_MS:uint=8000;
    private static const SEARCH_RANGE_MS:uint=4000;
    private static const LAB_CANCEL_DIAGNOSTIC:Boolean=false;
    private static var timer:uint;
    private static var openWatchdog:uint;
    private static var saved:Object;
    private static var prepared:Boolean;
    private static var closing:Boolean;
    private static var coinAward:uint;
    private static var raidPractice:Boolean;
    public static var status:String="arena idle";
    public static function get active():Boolean { return phase!=""; }
    public static function get battleRunning():Boolean { return phase=="battle"; }
    // The guest engine uses tutorial-PVE to preserve the local item namespace.
    // These are independent Arena/ghost fights, never Raid or campaign.
    // Starting is included solely for the native map initializer.
    public static function fullCombat(dm:Object):Boolean {
        return (phase=="starting"||phase=="battle") && !raidPractice &&
            dm.gameType==2 && dm.battleType=="regular" && dm.battleSubType=="mech" &&
            dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.player2PlayerID==dm.LOCAL_OPPONENT_ID;
    }
    public static function get rankedResult():Boolean { return phase=="settled" && ranked && !raidPractice; }
    private static function data():Object { return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(); }
    private static function screens():Object { return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance(); }
    private static function screenClass():Object { return getDefinitionByName(PKG+"BMScreensManager"); }
    private static const PROFILE_FIELDS:Array=["battlesVSComputer","winsVSComputer","winningStreakVSComputer","losingStreakVSComputer",
        "wonLastBattleVSComputer","onlineBattles","onlineWins","ladderWins","winLossStreak","totalWins","campaignWins",
        "missionsCompleted","tutorialLevel","level","lastLevel","XP","totalXPGained","gold","totalGoldGained",
        "tokens","tokens_bonus","tokens_supporter","nukes","arenaCoins"];
    private static function capture(p:Object):Object {
        var s:Object={};for each(var key:String in PROFILE_FIELDS) try {s[key]=p[key];} catch(e:Error) {}
        return s;
    }
    private static function restore(p:Object):void {
        if(!saved) return;
        for(var key:String in saved) try {p[key]=saved[key];} catch(e:Error) {}
        try {p.updateWinsTotal();} catch(err:Error) {}
    }
    private static function flush(dm:Object):void {
        if(dm.guestSharedObject.flush()!="flushed") throw Error("Local arena storage unavailable");
    }
    private static function text(value:String,size:int,x:int,y:int,w:int,h:int):TextField {
        var t:TextField=new TextField();t.defaultTextFormat=new TextFormat("_sans",size,0xFFFFFF,true,null,null,null,null,"center");
        t.text=value;t.x=x;t.y=y;t.width=w;t.height=h;t.mouseEnabled=false;return t;
    }
    private static function closeOverlay():void { if(overlay && overlay.parent) overlay.parent.removeChild(overlay);overlay=null; }
    // Raid presentation is deliberately unchanged in this Arena-only stage.
    private static function searching(screen:Object):void {
        var c:DisplayObjectContainer=screen as DisplayObjectContainer;
        overlay=new Sprite();overlay.graphics.beginFill(0,0.8);overlay.graphics.drawRect(0,0,800,500);overlay.graphics.endFill();
        var box:Sprite=new Sprite();box.graphics.lineStyle(3,0x1B9ED7);box.graphics.beginFill(0x0B2137);
        box.graphics.drawRoundRect(140,145,520,210,14);box.graphics.endFill();overlay.addChild(box);
        overlay.addChild(text(ranked?"LOCAL ARENA":raidPractice?"RAID PRACTICE • OFFLINE":"FRIEND GHOST • OFFLINE",23,140,165,520,36));
        overlay.addChild(text(ranked?"Searching for an offline bot...":raidPractice?"Loading captured raid mech...":"Loading friend-mech bot...",19,140,215,520,32));
        var cancel:Sprite=new Sprite();cancel.graphics.beginFill(0xA72D32);cancel.graphics.drawRoundRect(0,0,200,45,10);
        cancel.graphics.endFill();cancel.x=300;cancel.y=285;cancel.buttonMode=true;
        cancel.addChild(text("CANCEL",18,0,7,200,29));
        cancel.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void { cancelSearch(); });
        overlay.addChild(cancel);c.addChild(overlay);
    }
    // Actual AIR mobile taps use the display object's global coordinate
    // transform, never guessed stage/screen pixels or a replacement button.
    private static function searchBackHit(x:Number,y:Number):Boolean {
        if(phase!="search"||raidPractice||!timer||!searchInputVS||searchInputVS!==searchVS||
           !searchVS.parent||!searchVS.visible||!searchInputArea||!searchInputArea.stage)return false;
        var sm:Object=screens(), C:Object=screenClass(), b:Object=searchVS.btnCancel;
        if(sm.screenVS!==searchVS||!sm.isScreenOpened(C.SCR_VS)||sm.screenBlack.isActive())return false;
        // Never consume touches belonging to a visible independent modal.
        if(sm.isScreenOpened(C.SCR_CONFIRMATION)&&sm.screenConfirmation.visible)return false;
        if(sm.isScreenOpened(C.SCR_YES_NO_POPUP)&&sm.screenYesNoPopup.visible)return false;
        return b.visible && b.buttonCore.isButtonEnabled() && searchInputArea.hitTestPoint(x,y,false);
    }
    private static function cancelFromInput():void {
        if(phase!="search"||raidPractice||!searchInputVS||searchInputVS!==searchVS)return;
        // This is the actual native cancelClicked, already guarded to settle
        // exactly one local pending reservation and animate its normal close.
        searchVS.cancelClicked();
    }
    private static function deferCancelFromInput():void {
        var vs:Object=searchInputVS, match:uint=id;
        setTimeout(function():void{
            if(phase=="search"&&id==match&&vs===searchInputVS&&vs===searchVS)cancelFromInput();
        },0);
    }
    private static function onSearchMouseDown(e:MouseEvent):void {
        searchMouseArmed=searchBackHit(e.stageX,e.stageY);
    }
    private static function onSearchMouseUp(e:MouseEvent):void {
        var armed:Boolean=searchMouseArmed;searchMouseArmed=false;
        // Let the original mouse-up detector clear its visual down state.
        // If AIR suppresses the subsequent CLICK, the same correct tap still
        // reaches native cancel after the current event has fully dispatched.
        if(armed&&searchBackHit(e.stageX,e.stageY))deferCancelFromInput();
    }
    private static function onSearchClick(e:MouseEvent):void {
        if(!searchBackHit(e.stageX,e.stageY))return;
        e.stopImmediatePropagation();cancelFromInput();
    }
    private static function onSearchTouchBegin(e:TouchEvent):void {
        if(searchBackHit(e.stageX,e.stageY))searchTouchID=e.touchPointID;
    }
    private static function onSearchTouchEnd(e:TouchEvent):void {
        if(searchTouchID!=e.touchPointID)return;
        searchTouchID=-1;
        if(searchBackHit(e.stageX,e.stageY))deferCancelFromInput();
    }
    private static function onSearchTouchTap(e:TouchEvent):void {
        if(!searchBackHit(e.stageX,e.stageY))return;
        e.stopImmediatePropagation();cancelFromInput();
    }
    private static function onSearchRemoved(e:Event):void {
        if(e.target!==searchInputVS||searchInputVS!==searchVS||phase!="search")return;
        cancelSearch(false);searchVS=null;
    }
    private static function attachSearchInput(vs:Object):void {
        detachSearchInput();
        searchInputVS=vs;searchInputStage=vs.stage as Stage;
        searchInputArea=vs.btnCancel.mouseHitArea as DisplayObject;
        if(!searchInputArea)searchInputArea=vs.btnCancel as DisplayObject;
        if(!searchInputStage||!searchInputArea)throw Error("Native Back input unavailable");
        // Capture at the Stage before mcMainHolder's mobile router; also
        // listen at target/bubble for AIR events directly targeting Stage.
        for each(var capture:Boolean in [true,false]){
            searchInputStage.addEventListener(MouseEvent.MOUSE_DOWN,onSearchMouseDown,capture,10000,true);
            searchInputStage.addEventListener(MouseEvent.MOUSE_UP,onSearchMouseUp,capture,10000,true);
            searchInputStage.addEventListener(MouseEvent.CLICK,onSearchClick,capture,10000,true);
            searchInputStage.addEventListener(TouchEvent.TOUCH_BEGIN,onSearchTouchBegin,capture,10000,true);
            searchInputStage.addEventListener(TouchEvent.TOUCH_END,onSearchTouchEnd,capture,10000,true);
            searchInputStage.addEventListener(TouchEvent.TOUCH_TAP,onSearchTouchTap,capture,10000,true);
        }
        searchInputArea.addEventListener(MouseEvent.CLICK,onSearchClick,false,10000,true);
        searchInputArea.addEventListener(TouchEvent.TOUCH_TAP,onSearchTouchTap,false,10000,true);
        vs.addEventListener(Event.REMOVED_FROM_STAGE,onSearchRemoved,false,0,true);
    }
    private static function detachSearchInput():void {
        if(searchInputStage)for each(var capture:Boolean in [true,false]){
            searchInputStage.removeEventListener(MouseEvent.MOUSE_DOWN,onSearchMouseDown,capture);
            searchInputStage.removeEventListener(MouseEvent.MOUSE_UP,onSearchMouseUp,capture);
            searchInputStage.removeEventListener(MouseEvent.CLICK,onSearchClick,capture);
            searchInputStage.removeEventListener(TouchEvent.TOUCH_BEGIN,onSearchTouchBegin,capture);
            searchInputStage.removeEventListener(TouchEvent.TOUCH_END,onSearchTouchEnd,capture);
            searchInputStage.removeEventListener(TouchEvent.TOUCH_TAP,onSearchTouchTap,capture);
        }
        if(searchInputArea){
            searchInputArea.removeEventListener(MouseEvent.CLICK,onSearchClick);
            searchInputArea.removeEventListener(TouchEvent.TOUCH_TAP,onSearchTouchTap);
        }
        if(searchInputVS)searchInputVS.removeEventListener(Event.REMOVED_FROM_STAGE,onSearchRemoved);
        searchInputStage=null;searchInputArea=null;searchInputVS=null;
        searchMouseArmed=false;searchTouchID=-1;
    }
    // The original VS scene owns all PvP search artwork and animations.
    // Its onlineBattle argument controls visual presentation only: no PVP
    // game type, login, lobby callback, server or Kin bet is used.
    private static function openNativeSearch(screen:Object):void {
        var sm:Object=screens(), C:Object=screenClass();
        if(sm.screenVS)sm.removeScreen(C.SCR_VS);
        searchVS=null;nativeVSOpening=true;
        LocalArena.setSearching(screen,true);
        sm.addScreen(C.SCR_VS,true,null,[true]);
        searchVS=sm.screenVS;nativeVSOpening=false;
        if(!searchVS||!searchVS.parent)throw Error("Native search screen unavailable");
        attachSearchInput(searchVS);
        // Native open-animation completion, not the FIGHT tap, starts the
        // actual search delay. Slow AIR renderers must still get time to cancel.
        var vs:Object=searchVS, matchID:uint=id;
        openWatchdog=setTimeout(function():void {
            if(phase=="search" && id==matchID && searchVS===vs && !timer){
                status="arena search opening timeout";
                cancelSearch();sm.screenConfirmation.displayCustomMessage("Could not open the local search. Please try again.");
            }
        },20000);
        searchVS.activateScreen(function():void{LocalArena.setSearching(screen,false);});
    }
    // Called after the original VS open animation has made the Back button
    // interactive. No fake lobby callback, network, or Kin path is involved.
    public static function vsOpened(vs:Object):void {
        if(phase!="search"||raidPractice||searchVS!==vs||!vs.parent||timer)return;
        if(!vs.btnCancel.buttonCore.isButtonEnabled())return;
        clearTimeout(openWatchdog);openWatchdog=0;
        status="arena visible search "+id;
        timer=setTimeout(start,SEARCH_MIN_MS+int(Math.random()*SEARCH_RANGE_MS));
        if(LAB_CANCEL_DIAGNOSTIC){
            vs.txtTip.text="LAB BACK: "+vs.btnCancel.buttonCore.isButtonClickable()+" • "+String(screens().getTargetScreens());
            screens().createMultipleTextsBitmap("vs_tip",[vs.txtTip],"",vs);
        }
    }
    private static function removeNativeSearch():void {
        var sm:Object=screens(), C:Object=screenClass();
        if((searchVS && sm.screenVS===searchVS)||nativeVSOpening&&sm.screenVS)
            try {sm.removeScreen(C.SCR_VS);}catch(e:Error) {}
        searchVS=null;nativeVSOpening=false;
    }
    // Called at the exact native shadow preview generator boundary. Retain
    // native slide/tint/rotation, but construct only catalog-validated parts.
    public static function vsPreview(dm:Object,min:Number,max:Number):Object {
        if((phase=="search"||phase=="starting"||phase=="battle")&&!raidPractice&&parts){
            var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMMechStructure") as Class;
            var mech:Object=new C("itemID");
            mech.initialize(-1,0);
            for each(var part:Array in parts){
                var slot:String=String(part[1])+(int(part[2])>0?String(part[2]):"");
                mech[slot]=part[0];
                if(mech.hasOwnProperty(slot+"_colorID"))mech[slot+"_colorID"]=part.length>3?part[3]:0;
            }
            return mech;
        }
        return dm.createSpecificMechStructure_ItemBased(min,max);
    }
    public static function vsTip(dm:Object):String { return dm.tipsManager.getTip(); }
    // 0 = original path, 1 = locally accepted cancel (native close animation),
    // 2 = local search resolving/closing: suppress network and repeated hits.
    public static function vsCancel(vs:Object):int {
        if(!searchVS||vs!==searchVS)return 0;
        if(phase!="search")return 2;
        cancelSearch(false);
        var sm:Object=screens(), C:Object=screenClass();
        setTimeout(function():void{
            if(sm.screenVS===vs && searchVS===vs && phase==""){
                sm.removeScreen(C.SCR_VS);searchVS=null;
            }
        },1800);
        return 1;
    }
    private static function choose(dm:Object):Array {
        var rating:Number=Math.max(1,Math.min(150,dm.myPlayerData.getMechPowerRating(1,true)));
        for(var i:int=0;i<8;i++) {
            var p:Array=OfflineOpponents.make(dm,Math.max(1,rating-i)),weight:Number=0,weapon:Boolean=false;
            if(!p) continue;
            for each(var part:Array in p) {
                weight+=dm.itemsDB[part[0]].weight;
                if(part[1]=="sideWeapon"||part[1]=="topWeapon") weapon=true;
            }
            if(weapon && weight<=dm.weightMax) return p;
        }
        // A safe local fallback is the user's own consenting test-built gear,
        // not an arbitrary copied online player. All IDs and weight validated.
        var ghost:Object=LocalArenaGhost.localMirror(dm,1);
        return ghostParts(ghost);
    }
    private static function ghostParts(ghost:Object):Array {
        var result:Array=[];
        for each(var row:Object in ghost.parts) {
            var m:Array=/^(.*?)(\d+)$/.exec(row.slot);
            result.push([row.item,m?m[1]:row.slot,m?int(m[2]):0,row.color]);
        }
        return result;
    }
    // The original regular-PVE battle initializer clears mission data.
    // Never enter an independent practice/ranked battle while an unfinished
    // campaign is saved; completed stale result records may be cleared.
    private static function unfinishedCampaign(dm:Object):Boolean {
        return LocalCampaignResume.pending(dm)!=null;
    }
    public static function beginGhost(screen:Object,ghost:Object):void { begin(screen,ghost); }
    public static function beginRaidPractice(screen:Object,ghost:Object):void { begin(screen,ghost,true); }
    public static function begin(screen:Object,ghost:Object=null,raid:Boolean=false):void {
        if(active) return;
        var dm:Object=data();
        try {
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID || (dm.gameType!=1 && dm.gameType!=2)) throw Error("Local guest required");
            if(unfinishedCampaign(dm)) {screens().screenConfirmation.displayCustomMessage("Finish or abort your current campaign mission first.");return;}
            if(!dm.isMechReadyForBattle(1)) { screens().screenConfirmation.displayQuestionOrNotification("mechIsNotReady",1);return; }
            var blocked:String=dm.myPlayerData.isBlockedFromPlayingInCompetitveBattles(1);
            if(blocked) { screens().screenConfirmation.displayQuestionOrNotification(blocked);return; }
            if(dm.mechIsOverWeight([1])>0) { screens().screenConfirmation.displayQuestionOrNotification("weightBlock",1);return; }
            ranked=ghost==null;raidPractice=raid&&!ranked;ghostNick=null;coinAward=0;
            if(ranked) parts=choose(dm);
            else {var valid:Object=LocalArenaGhost.validate(dm,JSON.stringify(ghost));parts=ghostParts(valid);ghostNick=valid.nick;}
            if(!parts || parts.length<3) throw Error("No suitable local bot");
            state=dm.guestSharedObject.data.mechLocalArena;
            if(!state || state.version!=1) {state=LocalArena.fresh();dm.guestSharedObject.data.mechLocalArena=state;}
            id=LocalArena.reserve(state);if(!id) throw Error("A local match is already pending");
            saved=capture(dm.myProfile);
            botName=ranked?"BOT: "+["Raven","Atlas","Copper","Echo","Nova","Valkyrie","Circuit","Granite"][id%8]+" "+id:raidPractice?"RAID BOT: Captured 1":"GHOST: "+ghostNick;
            phase="search";status="arena searching "+id;
            flush(dm);
            pending=screen;
            if(raidPractice){
                searching(screen);
                timer=setTimeout(start,1800+int(Math.random()*1200));
            }else openNativeSearch(screen);
        } catch(e:Error) {
            status="arena begin "+e.message;cancelSearch();
            screens().screenConfirmation.displayCustomMessage("Local arena: "+e.message);
        }
    }
    private static function cancelSearch(removeVS:Boolean=true):void {
        detachSearchInput();
        clearTimeout(timer);timer=0;clearTimeout(openWatchdog);openWatchdog=0;
        closeOverlay();LocalBattleRecovery.stop();
        if(removeVS)removeNativeSearch();
        if(!raidPractice)LocalArena.setSearching(pending,false);
        try {if(state && id && state.pending==id) { LocalArena.settle(state,id,"cancel");flush(data()); }} catch(e:Error) {}
        phase="";id=0;parts=null;pending=null;prepared=false;saved=null;ranked=true;raidPractice=false;ghostNick=null;closing=false;
    }
    private static function start():void {
        detachSearchInput();
        timer=0;clearTimeout(openWatchdog);openWatchdog=0;
        if(phase!="search"||!pending||!pending.parent) {cancelSearch();return;}
        closeOverlay();
        var dm:Object=data(), sm:Object=screens(), C:Object=screenClass();
        try {
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID || (dm.gameType!=1 && dm.gameType!=2)) throw Error("Local battle engine unavailable");
            if(!raidPractice){
                if(!searchVS||!searchVS.parent||sm.screenVS!==searchVS)throw Error("Local search screen closed");
                searchVS.btnCancel.disableMe();
            }
            phase="starting";status="arena native start "+id;prepared=false;dm.userAutopilot=false;
            var matchID:uint=id;
            dm.startBattleVSComputer("regular","mech",-1,-1,-1,function(ok:Boolean):void {
                if(id!=matchID||phase!="starting")return;
                if(!ok||!prepared) { restore(dm.myProfile);cancelSearch();sm.screenConfirmation.displayCustomMessage("Local bot unavailable");return; }
                restore(dm.myProfile);phase="battle";status="arena battle "+id;
                // Match original regular themes 1..8 after the packaged
                // generalLibraryExt loads in the native pre-init sequence.
                // If unavailable, only base-library themes 1/2 are safe.
                var assets:Object=Object(getDefinitionByName(PKG+"BMExternalAssetsManager")).getInstance();
                dm.battle_backgroundID=raidPractice&&assets.generalLibraryExtensionLoaded?4:assets.generalLibraryExtensionLoaded?1+int(id%8):1+int(id%2);
                if(raidPractice)sm.addScreen(C.SCR_VS,true,null,[false]);
                sm.screenVS.addStartPVEBattleFunction(function():void {
                    // The native Arena screen's cleanup owns the original
                    // sun-ray tweens; keep Raid removal path untouched.
                    if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER)){
                        if(raidPractice)sm.removeScreen(C.SCR_MULTIPLAYER_LADDER);
                        else sm.screenMultiPlayerLadder.removeMe();
                    }
                    if(raidPractice&&sm.isScreenOpened(C.SCR_RAID_MENU))sm.removeScreen(C.SCR_RAID_MENU);
                    if(raidPractice&&sm.isScreenOpened(C.SCR_MAIN_MENU))sm.removeScreen(C.SCR_MAIN_MENU);
                    if(sm.isScreenOpened(C.SCR_TOP_BAR))sm.removeScreen(C.SCR_TOP_BAR);
                    sm.addBattleScreens();
                    LocalBattleRecovery.start();
                });
                if(raidPractice)sm.screenVS.activateScreen();
                sm.screenVS.battleStarted(dm.playersData[dm.LOCAL_OPPONENT_ID].mechStructures[1]);
            },false,0);
            restore(dm.myProfile);
        } catch(e:Error) {
            restore(dm.myProfile);status="arena start "+e.message;cancelSearch();
            sm.screenConfirmation.displayCustomMessage("Local arena start: "+e.message);
        }
    }
    // Stage at the native generator boundary instead of asking the old
    // regular-PVE generator to produce a random legacy inventory.
    public static function wantsOpponent(dm:Object,pid:int,mech:int):Boolean {
        return phase=="starting" && pid==dm.LOCAL_OPPONENT_ID &&
            dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.battleType=="regular" && mech==1;
    }
    public static function prepareOpponent(dm:Object,pid:int,mech:int):Boolean {
        if(!wantsOpponent(dm,pid,mech)) return false;
        if(!parts || parts.length<3)throw Error("Missing selected local bot");
        var inv:Object={}, counter:String="player"+pid+"playerItemIDCounter";
        var before:Number=dm[counter];
        try {
            dm[counter]=1;
            for each(var p:Array in parts) dm.addInventoryItem(pid,inv,p[0],1,p[1],p[2],p.length>3?p[3]:0,0);
            dm["playerData"+pid+"Inventory"]=inv;
            prepared=true;status="arena bot staged "+parts.length;
            return true;
        } catch(e:Error) {dm[counter]=before;status="arena opponent "+e.message;prepared=false;throw e;}
        return false;
    }
    // Native createPlayerData runs only after the selected parts are staged.
    public static function prepare(dm:Object,pid:int):void {
        if(!wantsOpponent(dm,pid,1))return;
        if(!prepared)prepareOpponent(dm,pid,1);
        try {dm["player"+pid+"Profile"].playerName=botName;}catch(e:Error) {status="arena name "+e.message;}
    }
    public static function showQuit():void {
        if(phase=="battle") {try {screens().screenBattleInterfaceTop.btnQuit.visible=true;}catch(e:Error) {}}
    }
    private static function finishState(result:String):Boolean {
        if(phase=="settled")return true;
        if(phase!="battle"||!state||!id) return false;
        var dm:Object=data();
        var won:Boolean=result=="youWon"||result=="opponentQuit";
        if(ranked) {
            if(!LocalArena.settle(state,id,won?"win":"loss"))return true;
            if(won)coinAward=LocalArenaEconomy.award(state);
            if(state.history.length){state.history[state.history.length-1].opponent=botName;state.history[state.history.length-1].coins=coinAward;}
            LocalArenaLeague.record(state,botName,won);
        } else {
            if(!LocalArena.settle(state,id,"cancel"))return true;
            if(raidPractice) {
                if(!(state.raidPracticeHistory is Array))state.raidPracticeHistory=[];
                state.raidPracticeHistory.push({id:id,raidID:467,mech:1,result:won?"win":"loss",at:Math.floor(new Date().time/1000)});
                if(state.raidPracticeHistory.length>30)state.raidPracticeHistory.shift();
            }else{
                if(!(state.ghostHistory is Array))state.ghostHistory=[];
                state.ghostHistory.push({id:id,nick:ghostNick,result:won?"win":"loss",at:Math.floor(new Date().time/1000)});
                if(state.ghostHistory.length>30)state.ghostHistory.shift();
            }
        }
        phase="settled";LocalBattleRecovery.stop();
        restore(dm.myProfile);
        dm.myProfile.lastLadderProgress=dm.myProfile.ladderProgress;
        dm.myProfile.ladderProgress=state.progress;
        LocalArenaEconomy.sync(dm);
        dm.saveGuestData("local arena result");
        flush(dm);
        status=(ranked?"arena ":"ghost ")+(won?"win":"loss")+" rank "+dm.getLadderRankByProgress(state.progress);
        return true;
    }
    public static function finishLocally(screen:Object,result:String):Boolean {
        if(phase=="settled")return true;
        if(phase!="battle")return false;
        var dm:Object=data(), previous:Number=dm.myProfile.ladderProgress;
        if(!finishState(result))return false;
        // Original local battle result screen with zero invented currency
        // rewards. Restore the original campaign/tutorial/online counters after
        // native UI processing; only separately stored local rank changes.
        dm.myProfile.ladderProgress=previous;
        // The native fourth argument feeds the displayed arena coin prize.
        // Gold/XP/nukes remain zero; only finishState awarded local coins.
        if(rankedResult)screen.finishBattleVSComputerSuccess(0,0,0,coinAward,null,state.progress,null);
        else screen.finishBattleVSComputerSuccess(0,0,0,0,null,state.progress,null);
        restore(dm.myProfile);
        dm.myProfile.ladderProgress=state.progress;
        LocalArenaEconomy.sync(dm);
        dm.saveGuestData("local arena native result");flush(dm);
        decorateResult();setTimeout(decorateResult,600);setTimeout(decorateResult,1800);setTimeout(restoreNativeContinue,3500);setTimeout(restoreNativeContinue,8000);
        return true;
    }
    // Native result screen refresh runs after the original TextHolder titles
    // are populated and before the prize animation. Do not rely on wall-clock
    // timeouts (slow AIR may attach this card later).
    public static function decorateRankedResult(r:Object):void {
        if(!rankedResult||closing||!r)return;
        // Original PvP result title localization; leave the stock tip.
        r.mcSubTitle.text=LocalArena.stockText("battleResult_battleRewards");
    }
    private static function decorateResult():void {
        if(phase!="settled"||closing)return;
        try {
            var sm:Object=screens(), r:Object=sm.screenBattleResult;
            if(!r||!r.parent)return;
            // Keep the original result artwork, subtitle, tip area and
            // animated native continue button; the patched doContinue routes
            // back to the local lobby without a server round trip.
            if(rankedResult)decorateRankedResult(r);
            else {
                r.mcSubTitle.text=raidPractice?"RAID PRACTICE":"GHOST PRACTICE";
                try{r.mcTip.text="Practice only • No ranked or coin rewards";}catch(tipError:Error){}
            }
            try{r.continueBtn.visible=true;}catch(btnError:Error){}
            try{if(r.nextMissionBtn)r.nextMissionBtn.visible=false;}catch(nextError:Error){}
            try{if(r.worldMapBtn)r.worldMapBtn.visible=false;}catch(mapError:Error){}

        } catch(e3:Error) {status="arena result UI "+e3.message;}
    }
    // The local zero-prize animation can finish with the native button still
    // scaled out or covered by its skip hit area. Restore that same original
    // button and route its normal click, without adding a replacement card.
    private static function restoreNativeContinue():void {
        if(phase!="settled"||closing)return;
        try {
            var r:Object=screens().screenBattleResult;
            if(!r||!r.parent)return;
            var b:Object=r.continueBtn;
            if(!b)return;
            b.visible=true;b.alpha=1;b.scaleX=1;b.scaleY=1;
            b.text="CONTINUE";b.enableMe();
            b.mouseEnabled=true;
            if(b.parent)b.parent.setChildIndex(b,b.parent.numChildren-1);
            b.addEventListener(MouseEvent.CLICK,onNativeContinue,false,0,true);
            try{r.mcTip.alpha=1;r.mcTip.visible=true;}catch(e2:Error){}
        }catch(e:Error){status="arena native continue "+e.message;}
    }
    private static function onNativeContinue(e:MouseEvent):void {
        if(phase=="settled"&&!closing)continueResult(screens().screenBattleResult);
    }
    public static function continueResult(screen:Object):Boolean {
        if(phase!="settled")return false;
        if(closing)return true;closing=true;
        try {screens().screenBattle.closeScreen();if(screen && screen.parent)screen.removeMe();}
        catch(e:Error) {closing=false;status="arena continue "+e.message;}
        return true;
    }
    public static function surrender():void { if(phase=="battle")finishState("playerQuit"); }
    public static function returnLobby(dm:Object):Boolean {
        if(phase!="settled") return false;
        restore(dm.myProfile);dm.myProfile.ladderProgress=state.progress;LocalArenaEconomy.sync(dm);dm.saveGuestData("local arena return");flush(dm);
        var wasRaid:Boolean=raidPractice;
        detachSearchInput();
        phase="";id=0;parts=null;pending=null;saved=null;prepared=false;ranked=true;raidPractice=false;ghostNick=null;closing=false;searchVS=null;nativeVSOpening=false;
        if(wasRaid)screens().screenTransitionsManager.mainMenu(true);
        else screens().screenTransitionsManager.multiplayerLadderClicked(true,false);
        return true;
    }
}
}
