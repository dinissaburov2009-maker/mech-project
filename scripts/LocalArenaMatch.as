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
import flash.utils.getTimer;

// A local bot session uses the original offline battle engine. Its ranks and
// history are local only; it never alters the player's campaign or online stats.
public class LocalArenaMatch {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var pending:Object;
    private static var state:Object;
    private static var phase:String="";
    private static var id:uint=0;
    private static var parts:Array;
    private static var teamParts:Array;
    private static var previewIndex:uint=0;
    private static var searchPreviews:Array;
    private static var ownPickSlots:Array;
    private static var enemyPickSlots:Array;
    private static var teamCount:int=1;
    private static var transitionPractice:Boolean;
    private static var pendingBattleStart:Function;
    // Bounded, read-only breadcrumbs for release AIR exceptions. Never log
    // item IDs/profile/nicknames; the red crash overlay remains visible.
    private static var pickTrace:Array=[];
    private static var pickTraceStart:Number=0;
    private static var pickLastTick:Number=-1;
    private static var pickNativeTicks:int=0,pickClockStart:int=0,pickNativeTickAt:int=0;
    private static function pickerPoint(event:String):void {
        if(teamCount<2||!id)return;
        if(!pickTraceStart)pickTraceStart=new Date().time;
        pickTrace.push(int(new Date().time-pickTraceStart)+":"+event);
        if(pickTrace.length>16)pickTrace.shift();
    }
    public static function traceNativePicker(vs:Object,step:int,a:*,b:*):void {
        if(vs!==searchVS||(phase!="pick"&&phase!="battle"))return;
        try {
            if(step==4){pickLastTick=int(new Date().time-pickTraceStart);if(phase=="pick"){pickNativeTicks++;pickNativeTickAt=getTimer();}return;}
            if(step==1)pickerPoint("build:"+(a is Array?(a as Array).join("/"):"?"));
            else if(step==2)pickerPoint("move:"+a+"/"+b);
            else if(step==3)pickerPoint("readyNative");
        }catch(e:Error){} // diagnostics must never change native control flow
    }
    public static function pickerCrashContext():String {
        if(!pickTrace.length&&teamCount<2)return "";
        var result:String="Arena picker: phase="+phase+" team="+teamCount+" lastTick="+pickLastTick+"\n"+pickTrace.join("> ");
        try {
            var vs:Object=searchVS,dm:Object=data();
            if(vs){
                var center:Object=vs.mcVSCenterInterface,ready:Object=vs.btnReady;
                if(center&&center.txtMechsSelected)result+="\nSelected="+center.txtMechsSelected.text;
                if(center&&center.mcClock&&center.mcClock.clock_10s&&center.mcClock.clock_1s)
                    result+=" clock="+center.mcClock.clock_10s.currentLabel+"/"+center.mcClock.clock_1s.currentLabel;
                if(ready)result+=" ready="+ready.visible+"/"+ready.isEnabled();
                result+=" cardHolders=";
                for(var side:int=1;side<=2;side++)for(var slot:int=1;slot<=3;slot++){
                    var card:Object=vs["player"+side+"PickMech"+slot+"Button"];
                    result+=card&&card.mcMechHolder?String(card.mcMechHolder.numChildren):"?";
                }
            }
            result+=" own="+ownPickSlots+" rival="+enemyPickSlots;
            if(dm.battleData&&dm.battleData.player1&&dm.battleData.player2)
                result+=" chosen="+dm.battleData.player1.chosenMechIDs+"/"+dm.battleData.player2.chosenMechIDs;
        }catch(e:Error){result+=" snapshot error="+e.errorID;}
        return result;
    }
    private static var botName:String;
    private static var opponentProgress:uint;
    private static var opponentSeed:uint;
    private static var opponentLevel:uint;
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
    private static var searchInputReady:Boolean;
    private static var searchMouseArmed:Boolean;
    private static var searchTouchID:int=-1;
    private static var pickMouseSlot:int;
    private static var pickMouseButton:Object;
    private static var pickTouchSlot:int;
    private static var pickTouchButton:Object;
    private static var lastPickSlot:int;
    private static var lastPickAt:Number;
    private static const SEARCH_MIN_MS:uint=8000;
    private static const SEARCH_RANGE_MS:uint=4000;
    private static const LAB_CANCEL_DIAGNOSTIC:Boolean=false;
    private static var exitStage:Stage;
    private static var exitScreen:Object,exitButton:Object;
    private static var exitArea:DisplayObject;
    private static var exitKind:String="";
    private static var exitDown:Boolean=false;
    private static var exitTouchID:int=-1;
    private static var closeTransitionStarted:Boolean=false;
    private static var timer:uint;
    private static var openWatchdog:uint;
    private static var saved:Object;
    private static var prepared:Boolean;
    private static var closing:Boolean;
    private static var settledResult:String="";
    private static var settledAt:Number=NaN;
    private static var coinAward:uint;
    private static var premiumPaid:Boolean=false;
    public static function get paidPremium():Boolean {return rankedResult&&premiumPaid;}
    private static var rankBefore:uint=1;
    private static var goldAward:uint, xpAward:uint, mixAward:uint;
    private static var visualReward:Object;
    private static var renderingReward:Boolean=false;
    // Native UI is presentation only: underlying rewards already committed.
    public static function showEarnedPrizes(r:Object):Boolean {
        if(!rankedResult||renderingReward)return false;
        renderingReward=true;
        try {
            var R:Class=getDefinitionByName("net.battleMechsMulti.data.BMRewardData") as Class;
            if(!visualReward)visualReward=new R({boxes:mixAward?[1000]:[]});
            r.setPrizes(goldAward,xpAward,coinAward,0,visualReward);
            return true;
        }finally{renderingReward=false;}
        return false;
    }
    // Native onAnimComplete would otherwise grant our display-only package twice.
    public static function isVisualReward(r:Object):Boolean {return visualReward!=null && r===visualReward;}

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
    // Only the local competitive battle uses PvP HUD presentation; never
    // change the guest gameType that owns the save and AI engine.
    public static function competitiveHud(dm:Object):Boolean {return ranked && opponentProgress>0 && fullCombat(dm);}
    // Native AI retains action ownership. Only a real ranked local rival's
    // current action can use these skill policies; never player autopilot,
    // practice/ghost, Raid, tutorial, campaign or online actors.
    private static function rankedRobotRank(dm:Object,pid:Number,battle:Object):int {
        if(!ranked||transitionPractice||phase!="battle"||!fullCombat(dm)||
           pid!=dm.LOCAL_OPPONENT_ID||!battle||battle!==screens().screenBattle||
           battle.currentPlayerID!=pid||battle.opponentPlayerID!=dm.LOCAL_PLAYER_ID||
           !dm.playersData[pid]||!(dm.playersData[pid].AP>=1)||opponentProgress<1||opponentProgress>125)return 0;
        return dm.getLadderRankByProgress(opponentProgress);
    }
    // Only the active ranked local team's native AI boundary may enqueue a
    // voluntary reserve switch. No practice, ghost or player-autopilot path.
    public static function rankedSwitch(pid:Number,caller:String):Boolean {
        var dm:Object=data(),b:Object=screens().screenBattle;
        var rank:int=rankedRobotRank(dm,pid,b),match:uint=replayCaptureID();
        if(rank==0||!match)return false;
        return LocalArenaTactics.trySwitch(dm,b,pid,rank,match,teamCount,caller);
    }
    public static function rankedDumbRatio(pid:Number,battle:Object,own:Object,other:Object):int {
        var dm:Object=data(),rank:int=rankedRobotRank(dm,pid,battle);
        if(rank==0)return -1; // original campaign/tutorial behavior
        // The native "play dumb" branch already validates walk/jump target
        // steps or consumes one ordinary shutdown AP. Permit small tactical
        // mistakes only at lower ranks, while ahead and fully on a map step.
        if(rank<=15||!own||!other||!(own.HP>other.HP)||
           own.currentStepVisual!=own.currentStepCode)return 0;
        return Math.min(30,(rank-15)*3);
    }
    public static function rankedWeapon(pid:Number,battle:Object):Object {
        var dm:Object=data(),rank:int=rankedRobotRank(dm,pid,battle);
        if(rank<1||rank>10)return null;
        // Native scorer uses actual damage/resistance, heat and energy
        // damage and resistance drain. All five flags require range, HP
        // cost/energy/ammo, heat headroom, uses, and native scripted guards.
        // Return only an existing legal candidate; no new action or stats.
        var weapons:Array=battle.getBestWeaponsToFire(pid,dm.LOCAL_PLAYER_ID,true,true,true,true,true);
        if(!weapons||!weapons.length)return null;
        try{
            var resolver:Object=Object(getDefinitionByName(PKG+"skills.BMMechStatsResolver"));
            var preferred:Object=LocalArenaTactics.preferWeapon(dm,battle,pid,weapons,opponentSeed,rank,resolver);
            if(preferred)return preferred;
        }catch(e:Error){trace("Local ranked contextual score",e.message);}
        for each(var weapon:Object in weapons){
            if(weapon&&(weapon.type=="sideWeapon"||weapon.type=="topWeapon")&&
               Number(weapon.equipmentID)>0&&isFinite(Number(weapon.damage)))return weapon;
        }
        return null;
    }
    public static function resultClass():Class {
        var prefix:String="net.battleMechsMulti.screens.battleResult.";
        return getDefinitionByName(prefix+(rankedResult?(coinAward>0?"BMScreenBattleResultPremiumWithArenaCoins":"BMScreenBattleResultPremium"):"BMScreenBattleResult")) as Class;
    }
    private static function premiumResult(r:Object):Boolean {
        var C:Class=getDefinitionByName("net.battleMechsMulti.screens.battleResult.BMScreenBattleResultPremium") as Class;
        return r is C;
    }
    public static function blockOfflineBonus():Boolean {
        if(!rankedResult)return false;
        screens().screenConfirmation.displayCustomMessage("Bonus videos and premium purchases are unavailable on a settled battle. Rewards are saved. Open Shop to buy Premium for future battles.");
        return true;
    }
    public static function hidePveControls():void {
        var dm:Object=data();
        if(!fullCombat(dm))return;
        dm.userAutopilot=false;
        dm.setGeneralSpeedRatioAsNormal(false);
        var top:Object=screens().screenBattleInterfaceTop;
        top.btnOptions.visible=false;top.btnOptions.disableMe();
        top.btnPauseReplay.visible=false;top.btnPlayReplay.visible=false;
    }
    public static function replayCaptureID():uint {
        return phase=="battle" && ranked && !raidPractice && !transitionPractice && teamCount>=1 && teamCount<=3 && state && state.pending==id?id:0;
    }
    public static function replayOpeningPlayer():int {
        return replayCaptureID()?LocalArena.openingFor(state,id):0;
    }
    public static function rankedOpeningActive(dm:Object):Boolean {
        return replayOpeningPlayer()!=0&&fullCombat(dm);
    }
    public static function get rankedResult():Boolean { return phase=="settled" && ranked && !raidPractice && !transitionPractice; }
    public static function get raidPracticeResult():Boolean { return phase=="settled" && raidPractice && !ranked && !transitionPractice; }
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
    private static function pickReadyHit(x:Number,y:Number):Boolean {
        if(phase!="pick"||!timer||!searchInputVS||searchInputVS!==searchVS||
           !searchVS.parent||!searchVS.visible||!searchInputArea||!searchInputArea.stage)return false;
        var sm:Object=screens(), C:Object=screenClass(), b:Object=searchVS.btnReady;
        if(sm.screenVS!==searchVS||!sm.isScreenOpened(C.SCR_VS)||sm.screenBlack.isActive())return false;
        if(sm.isScreenOpened(C.SCR_CONFIRMATION)&&sm.screenConfirmation.visible)return false;
        if(sm.isScreenOpened(C.SCR_YES_NO_POPUP)&&sm.screenYesNoPopup.visible)return false;
        return b&&b.visible&&b.isEnabled() && searchInputArea.hitTestPoint(x,y,false);
    }
    private static function searchActionHit(x:Number,y:Number):Boolean {
        return searchInputReady?pickReadyHit(x,y):searchBackHit(x,y);
    }
    private static function cancelFromInput():void {
        if(phase=="pick"&&searchInputReady&&searchInputVS===searchVS&&searchVS&&searchVS.btnReady&&searchVS.btnReady.visible&&searchVS.btnReady.isEnabled()){
            // Native Ready handler owns its animation, selected slots and callback.
            pickerPoint("readyTap");searchVS.btnReady.dispatchEvent(new Event("HIT"));pickerPoint("readyTapDone");return;
        }
        if(phase!="search"||raidPractice||!searchInputVS||searchInputVS!==searchVS)return;
        // This is the actual native cancelClicked, already guarded to settle
        // exactly one local pending reservation and animate its normal close.
        searchVS.cancelClicked();
    }
    private static function deferCancelFromInput():void {
        var vs:Object=searchInputVS, match:uint=id;
        setTimeout(function():void{
            if((phase=="search"||phase=="pick")&&id==match&&vs===searchInputVS&&vs===searchVS)cancelFromInput();
        },0);
    }
    // Native team cards are real BMVSPickMechInterface controls. Even a
    // complete preselected roster must support deselect/reselect to set order.
    // On AIR mobile the frame router may consume a card tap, just as Back.
    // Send only the original SELECT/DESELECT HIT, never a custom selection.
    private static function pickCardButton(slot:int):Object {
        if(phase!="pick"||!searchInputReady||!searchVS||!ownPickSlots||
           teamCount<2||ownPickSlots.indexOf(slot)<0)return null;
        var card:Object=searchVS["player1PickMech"+slot+"Button"];
        if(!card||!card.visible||!card.parent)return null;
        // BMBasicButton inherits BMIntractable.isEnabled(), not BMButtonCore.
        var b:Object=card.btnSelect&&card.btnSelect.visible?card.btnSelect:card.btnDeselect;
        return b&&b.visible&&b.isEnabled()?b:null;
    }
    private static function pickCardAt(x:Number,y:Number):int {
        if(phase!="pick"||!searchInputReady||!searchVS||!ownPickSlots||teamCount<2)return 0;
        var sm:Object=screens(),C:Object=screenClass();
        if(sm.screenVS!==searchVS||!sm.isScreenOpened(C.SCR_VS)||sm.screenBlack.isActive())return 0;
        if(sm.isScreenOpened(C.SCR_CONFIRMATION)&&sm.screenConfirmation.visible)return 0;
        if(sm.isScreenOpened(C.SCR_YES_NO_POPUP)&&sm.screenYesNoPopup.visible)return 0;
        for each(var slot:int in ownPickSlots){
            var card:Object=searchVS["player1PickMech"+slot+"Button"];
            var button:Object=pickCardButton(slot);
            if(!button)continue;
            var hit:DisplayObject=button as DisplayObject;
            if((card.mcHitArea&&card.mcHitArea.stage&&card.mcHitArea.hitTestPoint(x,y,false))||
               (hit&&hit.stage&&hit.hitTestPoint(x,y,false)))return slot;
        }
        return 0;
    }
    private static function dispatchPickCard(slot:int,expected:Object):void {
        if(phase!="pick"||slot<=0||!expected)return;
        var now:Number=new Date().time;
        if(lastPickSlot==slot&&now-lastPickAt<180)return;
        lastPickSlot=slot;lastPickAt=now;
        // A native mouse-up may already have toggled the card. Do not
        // toggle it back when a deferred or synthetic duplicate arrives.
        if(expected!==pickCardButton(slot))return;
        pickerPoint("cardTap:"+slot);expected.dispatchEvent(new Event("HIT"));pickerPoint("cardTapDone:"+slot);
    }
    private static function deferPickCard(slot:int,expected:Object):void {
        var match:uint=id, vs:Object=searchVS;
        setTimeout(function():void{
            if(phase=="pick"&&id==match&&vs===searchVS)dispatchPickCard(slot,expected);
        },0);
    }
    private static function onSearchMouseDown(e:MouseEvent):void {
        searchMouseArmed=searchActionHit(e.stageX,e.stageY);
        pickMouseSlot=searchMouseArmed?0:pickCardAt(e.stageX,e.stageY);
        pickMouseButton=pickMouseSlot>0?pickCardButton(pickMouseSlot):null;
    }
    private static function onSearchMouseUp(e:MouseEvent):void {
        var armed:Boolean=searchMouseArmed;searchMouseArmed=false;
        // Let the original mouse-up detector clear its visual down state.
        // If AIR suppresses the subsequent CLICK, the same correct tap still
        // reaches native cancel after the current event has fully dispatched.
        if(armed&&searchActionHit(e.stageX,e.stageY))deferCancelFromInput();
        else if(pickMouseSlot>0&&pickCardAt(e.stageX,e.stageY)==pickMouseSlot)deferPickCard(pickMouseSlot,pickMouseButton);
    }
    private static function onSearchClick(e:MouseEvent):void {
        if(searchActionHit(e.stageX,e.stageY)){e.stopImmediatePropagation();cancelFromInput();return;}
        var slot:int=pickCardAt(e.stageX,e.stageY);
        if(slot>0){
            e.stopImmediatePropagation();
            dispatchPickCard(slot,pickMouseSlot==slot&&pickMouseButton?pickMouseButton:pickCardButton(slot));
            pickMouseSlot=0;pickMouseButton=null;
        }
    }
    private static function onSearchTouchBegin(e:TouchEvent):void {
        if(searchActionHit(e.stageX,e.stageY))searchTouchID=e.touchPointID;
        else{
            pickTouchSlot=pickCardAt(e.stageX,e.stageY);
            if(pickTouchSlot>0){searchTouchID=e.touchPointID;pickTouchButton=pickCardButton(pickTouchSlot);}
        }
    }
    private static function onSearchTouchEnd(e:TouchEvent):void {
        if(searchTouchID!=e.touchPointID)return;
        searchTouchID=-1;
        if(searchActionHit(e.stageX,e.stageY))deferCancelFromInput();
        else if(pickTouchSlot>0&&pickCardAt(e.stageX,e.stageY)==pickTouchSlot)deferPickCard(pickTouchSlot,pickTouchButton);
    }
    private static function onSearchTouchTap(e:TouchEvent):void {
        if(searchActionHit(e.stageX,e.stageY)){e.stopImmediatePropagation();cancelFromInput();return;}
        var slot:int=pickCardAt(e.stageX,e.stageY);
        if(slot>0){
            e.stopImmediatePropagation();
            dispatchPickCard(slot,pickTouchSlot==slot&&pickTouchButton?pickTouchButton:pickCardButton(slot));
            pickTouchSlot=0;pickTouchButton=null;
        }
    }
    private static function onSearchRemoved(e:Event):void {
        if(e.target!==searchInputVS||searchInputVS!==searchVS||(phase!="search"&&phase!="pick"))return;
        cancelSearch(false);searchVS=null;
    }
    private static function attachSearchInput(vs:Object,ready:Boolean=false):void {
        detachSearchInput();
        searchInputVS=vs;searchInputStage=vs.stage as Stage;
        searchInputReady=ready;
        // Ready is a BMBasicButton (its own visible display), while Back is
        // the older BMButton_pictureE, which has a separate mouseHitArea.
        searchInputArea=ready?(vs.btnReady as DisplayObject):(vs.btnCancel.mouseHitArea as DisplayObject);
        if(!searchInputArea)searchInputArea=(ready?vs.btnReady:vs.btnCancel) as DisplayObject;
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
        searchInputStage=null;searchInputArea=null;searchInputVS=null;searchInputReady=false;
        searchMouseArmed=false;searchTouchID=-1;pickMouseSlot=0;pickMouseButton=null;pickTouchSlot=0;pickTouchButton=null;lastPickSlot=0;lastPickAt=0;
    }
    // The original VS scene owns all PvP search artwork and animations.
    // Its onlineBattle argument controls visual presentation only: no PVP
    // game type, login, lobby callback, server or Kin bet is used.
    private static function openNativeSearch(screen:Object):void {
        var sm:Object=screens(), C:Object=screenClass();
        if(sm.screenVS)sm.removeScreen(C.SCR_VS);
        searchVS=null;nativeVSOpening=true;previewIndex=0;
        LocalArena.setSearching(screen,true);
        sm.addScreen(C.SCR_VS,true,null,[true]);
        searchVS=sm.screenVS;nativeVSOpening=false;
        if(!searchVS||!searchVS.parent)throw Error("Native search screen unavailable");
        attachSearchInput(searchVS);
        if(teamCount>1)searchVS.addSearchForBattleFunction(null,teamCount);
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
    private static function itemStructure(build:Array):Object {
        var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMMechStructure") as Class;
        var mech:Object=new C("itemID");
        mech.initialize(-1,0);
        for each(var part:Array in build){
            var slot:String=String(part[1])+(int(part[2])>0?String(part[2]):"");
            mech[slot]=part[0];
            if(mech.hasOwnProperty(slot+"_colorID"))mech[slot+"_colorID"]=part.length>3?part[3]:0;
        }
        return mech;
    }
    // Distinguish visible geometry by native item family, not cosmetic
    // paints or level variants of the same chain. Exclude every actual
    // selected rival team build, including the third selectable reserve.
    private static function shadowKey(dm:Object,build:Array):String {
        var visible:Array=[];
        for each(var p:Array in build){
            if(!p||["leg","torso","sideWeapon","topWeapon","drone"].indexOf(String(p[1]))<0)continue;
            var item:Object=dm.itemsDB[p[0]];
            if(!item)return "";
            visible.push(String(p[1])+":"+int(p[2])+":"+String(item.chainID>0?item.chainID:item.itemID));
        }
        visible.sort();return visible.join("|");
    }
    private static function addShadow(dm:Object,build:Array,excluded:Object,seen:Object):void {
        if(!build||build.length<3)return;
        var key:String=shadowKey(dm,build);
        if(!key||excluded[key]||seen[key])return;
        seen[key]=true;searchPreviews.push(build);
    }
    private static function prepareSearchPreviews(dm:Object):void {
        searchPreviews=[];previewIndex=0;
        var excluded:Object={},seen:Object={};
        for each(var chosen:Array in teamParts){var key:String=shadowKey(dm,chosen);if(key)excluded[key]=true;}
        // Actual opponent seed is already fixed. Build detached visual
        // previews from other eligible same-rank identities only.
        var selectedStatus:String=LocalArenaBots.status;
        try{
            for each(var candidate:Object in LocalArenaLeague.previewRows(state,dm,opponentSeed,new Date().time)){
                for(var slot:int=1;slot<=Math.min(teamCount,3)&&searchPreviews.length<6;slot++){
                    var build:Array=LocalArenaBots.choose(dm,slot,candidate.seed,candidate.progress,candidate.level);
                    addShadow(dm,build,excluded,seen);
                }
                if(searchPreviews.length>=6)break;
            }
        }finally{LocalArenaBots.status=selectedStatus;}
        // Native original random preview is the bounded last resort only;
        // it cannot become the selected rival, and is still filtered by
        // visible family key. Never expose the actual selected build.
        if(searchPreviews.length<2){
            var pr:Number=dm.myPlayerData.getMechPowerRating(1,true);
            for(var attempt:int=0;attempt<6&&searchPreviews.length<2;attempt++){
                try{
                    var random:Object=dm.createSpecificMechStructure_ItemBased(Math.max(0,pr-1),pr+1);
                    var rows:Array=[];
                    for each(var name:String in ["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","drone"]){
                        var id:Number=Number(random[name]);if(!id||!dm.itemsDB[id])continue;
                        var m:Array=/^(sideWeapon|topWeapon)([1-4])$/.exec(name);
                        rows.push([id,m?m[1]:name,m?int(m[2]):0,0]);
                    }
                    if(random.torso>0&&random.leg>0)addShadow(dm,rows,excluded,seen);
                }catch(e:Error){} // try next cosmetic candidate, never mutate battle
            }
        }
        if(!searchPreviews.length)throw Error("Search previews unavailable. Please try again.");
    }
    public static function vsPreview(dm:Object,min:Number,max:Number):Object {
        // Original shadow holder owns its slide/tint/cycling animation.
        // Even a late fake-mech callback during resolving/picker/battle
        // receives another detached shadow, never parts/teamParts. Actual
        // reveal remains native battleStarted/startPickMechFlow below.
        if(searchPreviews&&searchPreviews.length&&!raidPractice&&
           ["search","starting","pick","battle"].indexOf(phase)>=0){
            var build:Array=searchPreviews[previewIndex%searchPreviews.length];
            previewIndex=(previewIndex+1)%searchPreviews.length;
            return itemStructure(build);
        }
        return dm.createSpecificMechStructure_ItemBased(min,max);
    }
    // Original 2v2 accepts any two of three ready/unlocked source slots.
    // Three-v-three retains every ready native slot, in user's selection order.
    private static function teamSlots():Array {return teamCount==3?[1,2,3]:[1,2];}
    public static function pickSlots(vs:Object,player:int):Array {
        if(phase=="pick"&&teamCount>1&&teamCount<=3&&vs===searchVS&&(player==1||player==2))
            return (player==1?ownPickSlots:enemyPickSlots).slice();
        return null;
    }
    public static function tooltipMech(pid:Number,player:Object):Object {
        var dm:Object=data(),b:Object=screens().screenBattle;
        if(fullCombat(dm)&&teamCount>1&&b&&b.parent)
            return b.getMechStructure(pid,player.selectedMechID);
        return player.mechStructures[player.selectedMechID];
    }
    // The native picker defaults to two selections. Its center panel and
    // selection logic already support arbitrary max, so set the private
    // stock max only for our active local team search (never online/Raid).
    public static function setNativePickLimit(vs:Object,count:int):Boolean {
        return phase=="search"&&ranked&&!raidPractice&&vs===searchVS&&
            count==teamCount&&count>1&&count<=3;
    }
    public static function nativeTeamCount(dm:Object,type:String,subType:String):uint {
        return phase=="starting" && ranked && !raidPractice && !transitionPractice &&
            teamCount>1 && teamCount<=3 && dm.player1PlayerID==dm.LOCAL_PLAYER_ID &&
            (dm.gameType==1||dm.gameType==2) && type=="regular" && subType=="mech"?teamCount:1;
    }
    // Native Ready -> BMDataManager.pickMechs. Never call the lobby socket
    // for the active local picker, including late duplicate Ready callbacks.
    public static function confirmPick(dm:Object,selected:Array):Boolean {
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID)return false;
        if(!active||!ranked||raidPractice||teamCount<2||teamCount>3)return true;
        if(phase!="pick")return true;
        pickerPoint("confirmEnter");
        var valid:Boolean=selected!=null&&selected.length==teamCount,slots:Array=[],seen:Object={};
        if(valid)for each(var raw:* in selected){
            var slot:int=int(raw);
            if(slot!=Number(raw)||seen[slot]||ownPickSlots.indexOf(slot)<0||
               slot>LocalArena.unlocked(dm)||!dm.isMechReadyForBattle(slot))valid=false;
            seen[slot]=true;slots.push(slot);
        }
        if(!valid||LocalArena.firstUnavailable(dm,teamCount)>0||dm.mechIsOverWeight([1,2,3])>0||
            dm.myPlayerData.isBlockedFromPlayingInCompetitveBattles(3)){
            cancelSearch();return true;
        }
        pickerPoint("confirmValid");clearTimeout(timer);timer=0;detachSearchInput();
        // Native selectionUpdate stores clicks in order for either format.
        // The battle maps positions via chosenMechIDs, without re-equipping.
        dm.battleData.player1.chosenMechIDs=slots.slice();
        var botSlots:Array=teamSlots();
        if(teamCount==2&&enemyPickSlots.length==3)botSlots=[[1,2],[1,3],[2,3]][id%3].slice();
        dm.battleData.player2.chosenMechIDs=botSlots;pickerPoint("chosenStored");
        phase="battle";status="arena battle "+id;
        if(pendingBattleStart==null){cancelSearch();return true;}
        pickerPoint("confirmClose");searchVS.addStartPVEBattleFunction(pendingBattleStart);pendingBattleStart=null;
        searchVS.battleStarted(dm.playersData[dm.LOCAL_OPPONENT_ID].mechStructures[1]);pickerPoint("confirmCloseDone");
        return true;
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
    private static function choose(dm:Object,slot:int=1):Array {
        return LocalArenaBots.choose(dm,slot,opponentSeed,int(opponentProgress),opponentLevel);
    }
    private static function ghostParts(dm:Object,ghost:Object,matchPaint:Boolean):Array {
        var result:Array=[];
        for each(var row:Object in ghost.parts) {
            var m:Array=/^(.*?)(\d+)$/.exec(row.slot);
            var type:String=m?String(m[1]):String(row.slot),color:Number=Number(row.color);
            // Native LOCAL_OPPONENT_ID uses explicit colorID, unlike the owner
            // (which resolves rarity/power when colorID is zero). Project the
            // same visual paint into the ephemeral opponent only. No template
            // mutation, no change to ranked/raid or explicit paint.
            if(matchPaint&&color==0&&["torso","leg","sideWeapon","topWeapon","drone"].indexOf(type)>=0)
                color=dm.getItemIDPowerColorID(row.item);
            result.push([row.item,type,m?int(m[2]):0,color]);
        }
        return result;
    }
    public static function ghostVisuals(dm:Object):Boolean {
        return !ranked&&!raidPractice&&!transitionPractice&&ghostNick!=null&&fullCombat(dm);
    }
    // Native English embedded HUD font cannot draw Cyrillic. For a ghost's
    // opponent name only, bake the same stock mobile HUD using the device
    // font temporarily, then restore the field before subsequent updates.
    public static function ghostNameBitmap(top:Object,player:Number,texts:Array):Boolean {
        if(player!=2||!ghostVisuals(data())||!ghostNick||!/[^\x20-\x7e]/.test(ghostNick))return false;
        var field:TextField=top.txtPlayer2Name as TextField;
        if(!field)throw Error("Ghost HUD name field missing");
        var originalText:String=field.text,originalEmbed:Boolean=field.embedFonts;
        var originalDefault:TextFormat=field.defaultTextFormat,originalFormat:TextFormat=field.getTextFormat();
        var fallback:TextFormat=field.getTextFormat();fallback.font="_sans";fallback.bold=true;
        try{
            field.embedFonts=false;field.defaultTextFormat=fallback;field.text="GHOST: "+ghostNick;field.setTextFormat(fallback);
            while(field.textWidth>field.width-4&&Number(fallback.size)>9){fallback.size=Number(fallback.size)-1;field.setTextFormat(fallback);}
            screens().createMultipleTextsBitmap("battleInterfaceTop_player"+player+"Attributes",texts,"",top.mcIconsHolder);
        }finally{
            field.embedFonts=originalEmbed;field.defaultTextFormat=originalDefault;field.text=originalText;field.setTextFormat(originalFormat);
        }
        return true;
    }
    // The original regular-PVE battle initializer clears mission data.
    // Never enter an independent practice/ranked battle while an unfinished
    // campaign is saved; completed stale result records may be cleared.
    private static function unfinishedCampaign(dm:Object):Boolean {
        return LocalCampaignResume.blocked(dm); // only proven terminal records can be cleared
    }
    public static function beginGhost(screen:Object,ghost:Object):void { begin(screen,ghost); }
    public static function beginRaidPractice(screen:Object,ghost:Object):void { begin(screen,ghost,true); }
    public static function transitionFallback(screen:Object):void {
        var sm:Object=screens(), C:Object=screenClass();
        sm.removeScreen(C.SCR_1V1_TO_2V2_TRANSITION_WARNING);
        begin(screen,null,false,true);
    }
    public static function begin(screen:Object,ghost:Object=null,raid:Boolean=false,fallback:Boolean=false):void {
        if(active) return;
        var dm:Object=data();
        try {
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID || (dm.gameType!=1 && dm.gameType!=2)) throw Error("Local guest required");
            if(unfinishedCampaign(dm)) {screens().screenConfirmation.displayCustomMessage("Finish or abort your current campaign mission first.");return;}
            if(!dm.isMechReadyForBattle(1)) { screens().screenConfirmation.displayQuestionOrNotification("mechIsNotReady",1);return; }
            ranked=ghost==null;raidPractice=raid&&!ranked;ghostNick=null;searchPreviews=null;previewIndex=0;settledResult="";settledAt=NaN;coinAward=0;goldAward=xpAward=mixAward=0;premiumPaid=false;visualReward=null;transitionPractice=false;teamCount=1;
            state=dm.guestSharedObject.data.mechLocalArena;
            if(!state || state.version!=1) {state=LocalArena.fresh();dm.guestSharedObject.data.mechLocalArena=state;}
            var rank:int=dm.getLadderRankByProgress(state.progress);
            if(ranked){
                teamCount=LocalArena.teamForRank(dm,state.progress);
                if(fallback){
                    // Native warning allows unrewarded 1v1 only at the
                    // transition rank, never as a bypass at higher ranks.
                    if(rank!=dm.get1v1to2v2TransitionRank()||teamCount!=2||LocalArena.pairReady(dm))return;
                    transitionPractice=true;teamCount=1;
                }else if(teamCount>1){
                    var unavailable:int=LocalArena.firstUnavailable(dm,teamCount);
                    if(unavailable>0){
                        if(teamCount==2&&rank>dm.getTopRankBattlesMinimumRank())
                            screens().addScreen(screenClass().SCR_1V1_TO_2V2_TRANSITION_WARNING);
                        else screens().screenConfirmation.displayQuestionOrNotification("mechIsNotReady",unavailable);
                        return;
                    }
                }
            }
            // Native 2v2 competitive/weight checks cover the first three
            // potential slots, even though only slots 1/2 are used here.
            var blocked:String=dm.myPlayerData.isBlockedFromPlayingInCompetitveBattles(teamCount>1?3:1);
            if(blocked) { screens().screenConfirmation.displayQuestionOrNotification(blocked);return; }
            var overweight:int=dm.mechIsOverWeight(teamCount>1?[1,2,3]:[1]);
            if(overweight>0) { screens().screenConfirmation.displayQuestionOrNotification("weightBlock",overweight);return; }
            opponentProgress=0;opponentSeed=0;opponentLevel=0;
            if(ranked){
                var rival:Object=LocalArenaLeague.select(state,dm,uint(state.sequence)+1);
                if(!rival)throw Error("Local rival record unavailable");
                botName=String(rival.nick);opponentProgress=uint(rival.progress);opponentSeed=uint(rival.seed);opponentLevel=uint(rival.level);
                parts=choose(dm,1);
            }
            else {var valid:Object=LocalArenaGhost.validate(dm,JSON.stringify(ghost));parts=ghostParts(dm,valid,!raidPractice);ghostNick=valid.nick;}
            if(!parts || parts.length<3) throw Error("No suitable local bot");
            teamParts=[parts];ownPickSlots=teamSlots();enemyPickSlots=teamSlots();
            var rosterCount:int=teamCount;
            if(teamCount==2&&LocalArena.unlocked(dm)>=3&&dm.isMechReadyForBattle(3)){
                rosterCount=3;ownPickSlots.push(3);enemyPickSlots.push(3);
            }
            for(var slot:int=2;slot<=rosterCount;slot++){
                var next:Array=choose(dm,slot);
                if(!next||next.length<3)throw Error("No suitable local team bot");
                teamParts.push(next);
            }
            if(!raidPractice)prepareSearchPreviews(dm);
            id=LocalArena.reserve(state);if(!id) throw Error("Local match reservation unavailable");
            if(ranked&&!transitionPractice&&!raidPractice){
                var ownRank:int=dm.getLadderRankByProgress(state.progress),rivalRank:int=dm.getLadderRankByProgress(opponentProgress);
                if(!LocalArena.stageOpening(state,id,ownRank,rivalRank,ownRank==rivalRank?Math.random():0))throw Error("Invalid ranked opening");
            }
            pickTrace=[];pickTraceStart=0;pickLastTick=-1;pickerPoint("reserved");
            saved=capture(dm.myProfile);
            if(!ranked)botName=raidPractice?"RAID BOT: Captured 1":"GHOST: "+ghostNick;
            // Save exactly the stable selected local rival ledger with the
            // reservation. Gear and HUD both use its pre-match progress.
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
        detachSearchInput();pickerPoint("cancel");
        clearTimeout(timer);timer=0;clearTimeout(openWatchdog);openWatchdog=0;
        closeOverlay();LocalBattleRecovery.stop();
        if(removeVS)removeNativeSearch();
        if(!raidPractice)LocalArena.setSearching(pending,false);
        if(teamCount>1)try {data().battleMechsPerPlayer=1;}catch(modeError:Error){}
        try {if(state && id && state.pending==id) { LocalArena.settle(state,id,"cancel");flush(data()); }} catch(e:Error) {}
        LocalArenaTactics.reset();
        phase="";id=0;parts=null;teamParts=null;searchPreviews=null;previewIndex=0;ownPickSlots=null;enemyPickSlots=null;teamCount=1;transitionPractice=false;pendingBattleStart=null;pending=null;prepared=false;saved=null;ranked=true;raidPractice=false;ghostNick=null;closing=false;
    }
    // Native 30-tick countdown is what the player sees. Under slow AIR
    // rendering it can lag behind a wall-clock timeout. Do not silently
    // cancel while the original clock is still moving; still bound stalled
    // or broken screens and allow the native Ready animation to finish.
    private static function watchPickClock(matchID:uint):void {
        if(id!=matchID||phase!="pick")return;
        var now:int=getTimer(),elapsed:Number=Number(now)-pickClockStart,since:Number=Number(now)-pickNativeTickAt;
        if(elapsed>=0&&elapsed<90000&&since>=0&&((pickNativeTicks<30&&since<5000)||(pickNativeTicks>=30&&since<750))){
            timer=setTimeout(function():void{watchPickClock(matchID);},1000);return;
        }
        pickerPoint("pickTimeout");cancelSearch();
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
            phase="starting";status="arena native start "+id;prepared=false;dm.userAutopilot=false;if(!raidPractice)dm.setGeneralSpeedRatioAsNormal(false);
            var matchID:uint=id;
            dm.startBattleVSComputer("regular","mech",-1,-1,-1,function(ok:Boolean):void {
                if(id!=matchID||phase!="starting")return;
                if(!ok||!prepared) { restore(dm.myProfile);cancelSearch();sm.screenConfirmation.displayCustomMessage("Local bot unavailable");return; }
                try {
                if(ranked&&!transitionPractice&&!raidPractice){
                    var startingSide:int=LocalArena.openingFor(state,matchID);
                    if(!startingSide)throw Error("Ranked opening reservation unavailable");
                    dm.battleData.startingPlayer=startingSide;
                }
                restore(dm.myProfile);phase=teamCount>1?"pick":"battle";status=phase=="pick"?"arena native team selection "+id:"arena battle "+id;
                // Match original regular themes 1..8 after the packaged
                // generalLibraryExt loads in the native pre-init sequence.
                // If unavailable, only base-library themes 1/2 are safe.
                var assets:Object=Object(getDefinitionByName(PKG+"BMExternalAssetsManager")).getInstance();
                dm.battle_backgroundID=raidPractice&&assets.generalLibraryExtensionLoaded?4:assets.generalLibraryExtensionLoaded?1+int(id%8):1+int(id%2);
                if(raidPractice)sm.addScreen(C.SCR_VS,true,null,[false]);
                var startBattle:Function=function():void {
                    if(id!=matchID||phase!="battle")return;
                    // The native Arena screen's cleanup owns the original
                    // sun-ray tweens; keep Raid removal path untouched.
                    if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER)){
                        if(raidPractice)sm.removeScreen(C.SCR_MULTIPLAYER_LADDER);
                        else sm.screenMultiPlayerLadder.removeMe();
                    }
                    if(raidPractice&&sm.isScreenOpened(C.SCR_RAID_MENU))sm.removeScreen(C.SCR_RAID_MENU);
                    if(raidPractice&&sm.isScreenOpened(C.SCR_MAIN_MENU))sm.removeScreen(C.SCR_MAIN_MENU);
                    if(sm.isScreenOpened(C.SCR_TOP_BAR))sm.removeScreen(C.SCR_TOP_BAR);
                    pickerPoint("battleScreens");sm.addBattleScreens();pickerPoint("battleScreensDone");
                    LocalBattleRecovery.start();
                };
                if(teamCount>1)pendingBattleStart=startBattle;
                else sm.screenVS.addStartPVEBattleFunction(startBattle);
                if(raidPractice)sm.screenVS.activateScreen();
                if(teamCount>1){
                    if(dm.battleMechsPerPlayer!=teamCount)throw Error("Incomplete local team");
                    // Native picker expects ITEM_ID preview structures.
                    var previews:Array=[];
                    for(var slot:int=1;slot<=teamParts.length;slot++){
                        if(!dm.isMechReadyForBattle(slot,dm.LOCAL_OPPONENT_ID))throw Error("Incomplete local team");
                        previews.push(itemStructure(teamParts[slot-1]));
                    }
                    if(previews.length==2)previews.push(null);
                    pickNativeTicks=0;pickClockStart=getTimer();pickNativeTickAt=pickClockStart;
                    timer=setTimeout(function():void{watchPickClock(matchID);},30000);
                    pickerPoint("pickAttach");attachSearchInput(searchVS,true);
                    pickerPoint("pickFlow");sm.screenVS.startPickMechFlow(previews);pickerPoint("pickFlowDone");
                }else sm.screenVS.battleStarted(dm.playersData[dm.LOCAL_OPPONENT_ID].mechStructures[1]);
                }catch(teamError:Error){status="arena team prepare "+teamError.message;cancelSearch();sm.screenConfirmation.displayCustomMessage("Local team unavailable");}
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
            dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.battleType=="regular" && mech>=1 && mech<=teamCount;
    }
    public static function prepareOpponent(dm:Object,pid:int,mech:int):Boolean {
        if(!wantsOpponent(dm,pid,mech)) return false;
        if(prepared)return true; // native per-slot calls never replace staged team
        if(!teamParts||teamParts.length<teamCount||teamParts.length>3)throw Error("Missing selected local bot team");
        var inv:Object={}, counter:String="player"+pid+"playerItemIDCounter";
        var before:Number=dm[counter];
        try {
            dm[counter]=1;
            for(var slot:int=1;slot<=teamParts.length;slot++){
                var build:Array=teamParts[slot-1];
                if(!build||build.length<3)throw Error("Missing bot build");
                for each(var p:Array in build)dm.addInventoryItem(pid,inv,p[0],slot,p[1],p[2],p.length>3?p[3]:0,0);
            }
            dm["playerData"+pid+"Inventory"]=inv;
            prepared=true;status="arena bot team staged "+teamCount;
            return true;
        } catch(e:Error) {dm[counter]=before;status="arena opponent "+e.message;prepared=false;throw e;}
        return false;
    }
    // Native createPlayerData runs only after the selected parts are staged.
    public static function prepare(dm:Object,pid:int):void {
        if(!wantsOpponent(dm,pid,1))return;
        if(!prepared)prepareOpponent(dm,pid,1);
        try {var opponent:Object=dm["player"+pid+"Profile"];opponent.playerName=ranked?LocalArenaLeague.displayNick(botName):botName;if(ranked&&opponentProgress>0){opponent.ladderProgress=opponentProgress;opponent.level=opponentLevel;}}catch(e:Error) {status="arena name "+e.message;}
    }
    public static function showQuit():void {
        try {
            var dm:Object=data(),top:Object=screens().screenBattleInterfaceTop;
            if(fullCombat(dm)&&phase=="battle"){
                top.btnQuit.visible=true;attachExitInput(top,top.btnQuit,"quit");return;
            }
            // Original tutorial-PVE type hides Quit unconditionally even
            // after training. Expose the stock control for ordinary offline
            // campaign battles only, never actual tutorial or Raid.
            if(dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.battleType=="mission"&&
               dm.myProfile.missionID>0&&!dm.raidData.isRaidInProgress()&&
               !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())
                top.btnQuit.visible=true;
        }catch(e:Error){trace("Local quit button",e.message);}
    }
    // Mobile's display-list router can consume the stock nested result
    // controls' HIT events. Capture only the actual visible native button's
    // global bounds; defer release so native handlers may run first.
    private static function exitHit(x:Number,y:Number):Boolean {
        try {
            if(!exitScreen||!exitButton||!exitArea||!exitArea.stage||!exitScreen.parent||!exitScreen.visible||!exitButton.visible)return false;
            var sm:Object=screens(),C:Object=screenClass();
            if(sm.screenBlack.isActive())return false;
            if(sm.isScreenOpened(C.SCR_CONFIRMATION)&&sm.screenConfirmation.visible)return false;
            if(sm.isScreenOpened(C.SCR_YES_NO_POPUP)&&sm.screenYesNoPopup.visible)return false;
            if(sm.isScreenOpened(C.SCR_DISPLAY_REWARD)&&sm.screenDisplayReward.visible)return false;
            if(exitKind=="quit"){
                if(phase!="battle"||!fullCombat(data())||sm.screenBattleInterfaceTop!==exitScreen)return false;
            }else if(exitKind=="reward"){
                if(phase!="settled"||closing||sm.screenBattleResult!==exitScreen||!sm.isScreenOpened(C.SCR_BATTLE_RESULT))return false;
            }else if(exitKind=="rank"){
                if(phase!="settled"||!closing||sm.screenLadderStatus!==exitScreen||!sm.isScreenOpened(C.SCR_LADDER_STATUS))return false;
            }else return false;
            // Stock reward Continue/Claim/Skip are BMBasicButton; rank OK
            // and battle Quit are legacy BMButton. Do not query undefined core.
            return (exitKind=="reward"?exitButton.isEnabled():exitButton.buttonCore.isButtonEnabled())&&exitArea.hitTestPoint(x,y,false);
        }catch(e:Error){return false;}
        return false;
    }
    private static function exitAction():void {
        var sm:Object=screens(),kind:String=exitKind,screen:Object=exitScreen;
        if(!screen)return;
        if(kind=="quit"&&phase=="battle"&&sm.screenBattleInterfaceTop===screen)sm.screenBattle.quitClicked();
        else if(kind=="reward"&&phase=="settled"&&!closing&&sm.screenBattleResult===screen)continueResult(screen);
        else if(kind=="rank"&&phase=="settled"&&closing&&sm.screenLadderStatus===screen){
            detachExitInput();try{screen.closeClicked();}finally{if(phase=="settled"&&!closeTransitionStarted)closeSettledBattle(sm.screenBattle);}
        }
    }
    private static function deferExit(x:Number,y:Number):void {
        var match:uint=id,screen:Object=exitScreen,kind:String=exitKind;
        setTimeout(function():void{if(id==match&&screen===exitScreen&&kind==exitKind&&exitHit(x,y))exitAction();},0);
    }
    private static function exitMouseDown(e:MouseEvent):void {exitDown=exitHit(e.stageX,e.stageY);}
    private static function exitMouseUp(e:MouseEvent):void {var armed:Boolean=exitDown;exitDown=false;if(armed&&exitHit(e.stageX,e.stageY))deferExit(e.stageX,e.stageY);}
    private static function exitClick(e:MouseEvent):void {if(exitHit(e.stageX,e.stageY)){e.stopImmediatePropagation();exitAction();}}
    private static function exitTouchBegin(e:TouchEvent):void {if(exitHit(e.stageX,e.stageY))exitTouchID=e.touchPointID;}
    private static function exitTouchEnd(e:TouchEvent):void {if(exitTouchID==e.touchPointID){exitTouchID=-1;if(exitHit(e.stageX,e.stageY))deferExit(e.stageX,e.stageY);}}
    private static function exitTouchTap(e:TouchEvent):void {if(exitHit(e.stageX,e.stageY)){e.stopImmediatePropagation();exitAction();}}
    private static function exitRemoved(e:Event):void {if(e.target===exitScreen)detachExitInput();}
    private static function attachExitInput(screen:Object,button:Object,kind:String):void {
        if(!screen||!button||!screen.stage)return;
        if(exitScreen===screen&&exitButton===button&&exitKind==kind)return;
        detachExitInput();
        exitScreen=screen;exitButton=button;exitKind=kind;exitStage=screen.stage as Stage;
        if(kind!="reward")try{exitArea=button.mouseHitArea as DisplayObject;}catch(areaError:Error){}
        if(!exitArea)exitArea=button as DisplayObject;
        if(!exitStage||!exitArea){detachExitInput();return;}
        for each(var capture:Boolean in [true,false]){
            exitStage.addEventListener(MouseEvent.MOUSE_DOWN,exitMouseDown,capture,10000,true);
            exitStage.addEventListener(MouseEvent.MOUSE_UP,exitMouseUp,capture,10000,true);
            exitStage.addEventListener(MouseEvent.CLICK,exitClick,capture,10000,true);
            exitStage.addEventListener(TouchEvent.TOUCH_BEGIN,exitTouchBegin,capture,10000,true);
            exitStage.addEventListener(TouchEvent.TOUCH_END,exitTouchEnd,capture,10000,true);
            exitStage.addEventListener(TouchEvent.TOUCH_TAP,exitTouchTap,capture,10000,true);
        }
        screen.addEventListener(Event.REMOVED_FROM_STAGE,exitRemoved,false,0,true);
    }
    private static function detachExitInput():void {
        if(exitStage)for each(var capture:Boolean in [true,false]){
            exitStage.removeEventListener(MouseEvent.MOUSE_DOWN,exitMouseDown,capture);
            exitStage.removeEventListener(MouseEvent.MOUSE_UP,exitMouseUp,capture);
            exitStage.removeEventListener(MouseEvent.CLICK,exitClick,capture);
            exitStage.removeEventListener(TouchEvent.TOUCH_BEGIN,exitTouchBegin,capture);
            exitStage.removeEventListener(TouchEvent.TOUCH_END,exitTouchEnd,capture);
            exitStage.removeEventListener(TouchEvent.TOUCH_TAP,exitTouchTap,capture);
        }
        if(exitScreen)exitScreen.removeEventListener(Event.REMOVED_FROM_STAGE,exitRemoved);
        exitStage=null;exitScreen=null;exitButton=null;exitArea=null;exitKind="";exitDown=false;exitTouchID=-1;
    }
    // Keep the native battle cleanup and its local lobby hook. If the
    // original screen transition never calls back, hand over exactly once.
    private static function raidPracticeCleanupAllowed(dm:Object):Boolean {
        return raidPracticeResult && dm.gameType==2 && dm.battleType=="regular" && dm.battleSubType=="mech" &&
            dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.player2PlayerID==dm.LOCAL_OPPONENT_ID &&
            dm.myProfile!=null && dm.myProfile.missionID==0 &&
            dm.raidData!=null && !dm.raidData.isRaidInProgress();
    }
    public static function closeSettledBattle(screen:Object):Boolean {
        if(phase!="settled"||screens().screenBattle!==screen)return false;
        // Captured practice owns the same settled native regular battle.
        // Previously it removed the result panel without starting cleanup.
        // Do not admit real raid maps, remote battles or another scene.
        if(raidPractice&&!raidPracticeCleanupAllowed(data()))return false;
        if(closeTransitionStarted)return true;
        closeTransitionStarted=true;detachExitInput();
        var sm:Object=screens(),match:uint=id,called:Boolean=false;
        var clean:Function=function():void {
            if(called||phase!="settled"||id!=match)return;
            called=true;
            try{screen.cleanBattle(false);}
            catch(e:Error){status="Arena cleanup: "+e.message;sm.screenBlack.unBlockOpeningScreen();sm.screenConfirmation.displayCustomMessage("Battle rewards are saved. Reopen the game if the lobby does not return.");}
        };
        try {
            if(sm.isScreenOpened(screenClass().SCR_CONFIRMATION))sm.removeScreen(screenClass().SCR_CONFIRMATION);
            if(!sm.screenBlack.isActive())sm.screenBlack.activateBlackScreen(clean,true,true,null,0);
            else {sm.screenBlack.unBlockOpeningScreen();setTimeout(clean,1);}
            setTimeout(function():void{if(!called&&phase=="settled"&&id==match){sm.screenBlack.unBlockOpeningScreen();clean();}},12000);
        }catch(e:Error){setTimeout(clean,1);}
        return true;
    }
    private static function finishState(result:String):Boolean {
        if(phase=="settled")return true;
        if(phase!="battle"||!state||!id) return false;
        if(state.pending!=id)throw Error("Arena reservation no longer owns this result");
        if(["youWon","youLost","playerQuit","opponentQuit"].indexOf(result)<0)throw Error("Unknown native arena result");
        // The entire ranked terminal transaction shares this one timestamp.
        // In particular high-win quote, daily ledger, clan week and season
        // rollover cannot disagree if native completion spans UTC midnight.
        var completedAt:Number=new Date().time;
        var dm:Object=data();
        var won:Boolean=result=="youWon"||result=="opponentQuit";
        restore(dm.myProfile);
        var p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data;
        var snapshot:Object=JSON.parse(JSON.stringify(state)), before:Object=capture(p);
        // Fuel stays outside the transient combat snapshot: timer earnings
        // during the fight remain intact. Only settlement rollback restores it.
        var priorFuel:int=int(p.battleCredits),priorFuelStamp:Number=dm.lastBattleCreditAddon;
        var priorLevels:*=root.mechLevelRewards;
        var priorClan:*=LocalClanRewards.backup(dm);
        rankBefore=uint(snapshot.progress);
        var packages:Array=p.freePackages.concat(), priorProgress:Number=p.ladderProgress, priorLast:Number=p.lastLadderProgress;
        var priorSkills:Array=p.skills is Array?p.skills.concat():null;
        try {
        if(ranked&&!transitionPractice) {
            if(!LocalArena.openingFor(state,id))throw Error("Ranked opening reservation changed");
            var beforeRank:int=dm.getLadderRankByProgress(state.progress);
            var wantedGold:uint=won?LocalArenaEconomy.winGold(state,beforeRank,completedAt):LocalArenaEconomy.lossGold(state);
            var wantedXP:uint=won?LocalArenaEconomy.winXP(state,beforeRank,completedAt):25;
            premiumPaid=result!="playerQuit"&&LocalArenaEconomy.premiumActive();
            wantedGold=LocalArenaEconomy.premiumAmount(wantedGold,won,premiumPaid);
            wantedXP=LocalArenaEconomy.premiumAmount(wantedXP,won,premiumPaid);
            if(!LocalArena.settle(state,id,won?"win":"loss",result!="playerQuit",completedAt,teamCount))throw Error("Arena result ownership changed");
            if(won&&!raidPractice&&state.history.length)LocalClanRewards.stageWin(dm,id,completedAt);
            else if(!won&&!raidPractice&&state.history.length)LocalClanRewards.stageLoss(dm,id,completedAt);
            LocalArenaSeason.credit(dm,state);
            if(won && LocalArenaEconomy.remainingWins(state,completedAt)>0) {
                coinAward=LocalArenaEconomy.award(state,beforeRank,premiumPaid,completedAt);mixAward=1;
                LocalArenaEconomy.queueMix(state,beforeRank,id);
                p.freePackages.push(1000);
            }
            // Quit/surrender is a ranked loss, not an earned payout.
            if(result!="playerQuit") {
                p.gold=Math.min(2147483647,Number(p.gold)+wantedGold);
                p.XP=Math.min(2147483647,Number(p.XP)+wantedXP);
                goldAward=Math.max(0,Number(p.gold)-Number(before.gold));
                xpAward=Math.max(0,Number(p.XP)-Number(before.XP));
                p.totalGoldGained=Math.min(2147483647,Number(p.totalGoldGained)+goldAward);
                p.totalXPGained=Math.min(2147483647,Number(p.totalXPGained)+xpAward);
                if(xpAward>0){
                    LocalCampaignLoot.refillForEarnedXP(dm,Number(before.XP),int(before.level));
                    LocalLevelRewards.stage(dm,Number(before.XP),int(before.level));
                    p.level=Math.max(p.level,dm.getLevelForXp(p.XP,p.level));
                }
            }
            if(state.history.length){state.history[state.history.length-1].opponent=botName;state.history[state.history.length-1].coins=coinAward;state.history[state.history.length-1].gold=goldAward;state.history[state.history.length-1].xp=xpAward;state.history[state.history.length-1].mix=mixAward;state.history[state.history.length-1].premium=premiumPaid;}
            LocalArenaLeague.record(state,botName,won,teamCount);
            if(result=="youWon"||result=="youLost")LocalArenaReplay.attach(dm,state,id,won?"win":"loss");
        } else if(transitionPractice){
            // Native transition fallback explicitly promises no prizes/rank.
            if(!LocalArena.settle(state,id,"cancel"))throw Error("Practice result ownership changed");
        } else {
            if(!LocalArena.settle(state,id,"cancel"))throw Error("Practice result ownership changed");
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

        dm.myProfile.lastLadderProgress=rankBefore;
        dm.myProfile.ladderProgress=state.progress;
        LocalArenaEconomy.sync(dm,completedAt);
        var expectedArena:String=JSON.stringify(state),stagedClan:*=LocalClanRewards.backup(dm);
        var expectedClan:String=stagedClan===undefined?null:JSON.stringify(stagedClan);
        dm.saveGuestData("local arena result");
        flush(dm);
        var savedClan:*=LocalClanRewards.backup(dm);
        if(root.profile.gold!=p.gold || root.profile.XP!=p.XP || root.profile.battleCredits!=p.battleCredits || root.profile.freePackages!=p.getFreePackagesString()||
           root.mechLocalArena!==state||JSON.stringify(root.mechLocalArena)!=expectedArena||state.pending!==0||
           (savedClan===undefined?null:JSON.stringify(savedClan))!==expectedClan)throw Error("Arena reward save mismatch");
        // Later native cleanup calls restore; retain committed economy fields.
        saved=capture(p);
        settledResult=result;settledAt=completedAt;phase="settled";
        }catch(e:Error){
            root.mechLocalArena=state=snapshot;
            LocalClanRewards.restore(dm,priorClan);
            if(priorLevels===undefined)delete root.mechLevelRewards;else root.mechLevelRewards=priorLevels;
            for(var key:String in before)p[key]=before[key];
            p.freePackages=packages;p.ladderProgress=priorProgress;p.lastLadderProgress=priorLast;p.skills=priorSkills;
            p.battleCredits=priorFuel;dm.lastBattleCreditAddon=priorFuelStamp;
            LocalLevelRewards.restore(dm);
            try{dm.battleCreditsManager.setBattleCredits(priorFuel);}catch(fuelUI:Error){}
            goldAward=xpAward=coinAward=mixAward=0;premiumPaid=false;
            // The snapshot includes the prior daily clock, skills and coins.
            // Do not call sync here; it normalizes the ledger and could advance
            // midnight despite the failed result. Restore exact native fields.
            try{dm.saveGuestData("arena reward rollback");flush(dm);}catch(rollback:Error){}
            throw e;
        }
        // Native visual/timer cleanup runs only after the durable terminal
        // commit. A UI exception must not roll back an already settled win.
        try{LocalArenaTurnClock.clear();}catch(clockUI:Error){trace("Arena clock cleanup",clockUI.message);}
        try{LocalBattleRecovery.stop();}catch(recoveryUI:Error){trace("Arena recovery cleanup",recoveryUI.message);}
        try{detachExitInput();}catch(inputUI:Error){trace("Arena input cleanup",inputUI.message);}
        closeTransitionStarted=false;
        status=(ranked?"arena ":"ghost ")+(won?"win":"loss")+" rank "+dm.getLadderRankByProgress(state.progress);
        return true;
    }
    public static function finishLocally(screen:Object,result:String):Boolean {
        if(phase=="settled")return true;
        if(phase!="battle")return false;
        var dm:Object=data(), previous:Number=dm.myProfile.ladderProgress;
        try{if(!finishState(result))return false;}catch(e:Error){status="Arena payout not saved: "+e.message;screens().screenConfirmation.displayCustomMessage(status);return true;}
        // A natural result can land while the old quit confirmation is open.
        // Remove only that now-stale native question, never another dialog.
        if(!raidPractice&&result!="playerQuit")dismissArenaQuitPrompt(screens());
        // Rewards were committed in the same transaction as the local rank.
        // Pass zero to the native settlement; its setPrizes hook supplies earned display values.
        dm.myProfile.ladderProgress=previous;

        screen.finishBattleVSComputerSuccess(0,0,0,0,null,state.progress,null);
        restore(dm.myProfile);
        dm.myProfile.ladderProgress=state.progress;
        dm.myProfile.lastLadderProgress=rankBefore;
        LocalArenaEconomy.sync(dm,settledAt);
        dm.saveGuestData("local arena native result");flush(dm);
        decorateResult();setTimeout(decorateResult,600);setTimeout(decorateResult,1800);setTimeout(restoreNativeContinue,3500);setTimeout(restoreNativeContinue,8000);
        return true;
    }
    // Native result screen refresh runs after the original TextHolder titles
    // are populated and before the prize animation. Do not rely on wall-clock
    // timeouts (slow AIR may attach this card later).
    public static function resultReady(r:Object):void {
        if(phase!="settled"||closing||!r||!r.parent||screens().screenBattleResult!==r)return;
        if(rankedResult&&premiumResult(r)){
            attachExitInput(r,paidPremium?r.mcBonusPrizePanel.btnClaim:r.mcRegularPrizePanel.btnSkip,"reward");
            var match:uint=id;
            setTimeout(function():void{if(id==match&&screens().screenBattleResult===r)restoreNativeContinue();},8000);
        }
    }
    public static function decorateRankedResult(r:Object):void {
        if(!rankedResult||closing||!r||premiumResult(r))return;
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
            if(rankedResult){if(premiumResult(r)){attachExitInput(r,paidPremium?r.mcBonusPrizePanel.btnClaim:r.mcRegularPrizePanel.btnSkip,"reward");return;}decorateRankedResult(r);}
            else {
                r.mcSubTitle.text=raidPractice?"RAID PRACTICE":"GHOST PRACTICE";
                try{r.mcTip.text="Practice only • No ranked or coin rewards";}catch(tipError:Error){}
            }
            try{r.continueBtn.visible=true;attachExitInput(r,r.continueBtn,"reward");}catch(btnError:Error){}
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
            // Stock premium card uses Skip Bonus, not the campaign Continue.
            // Keep its native click flow and attach one idempotent native
            // mouse fallback for AIR's mobile dispatch.
            if(rankedResult&&premiumResult(r)){
                var skip:Object=paidPremium?r.mcBonusPrizePanel.btnClaim:r.mcRegularPrizePanel.btnSkip;
                if(skip){
                    skip.visible=true;skip.alpha=1;skip.scaleX=1;skip.scaleY=1;skip.enableMe();skip.mouseEnabled=true;
                    r.mcSkipHitArea.visible=false;
                    skip.addEventListener(MouseEvent.CLICK,onNativeContinue,false,0,true);
                    attachExitInput(r,skip,"reward");
                }
                return;
            }
            var b:Object=r.continueBtn;
            if(!b)return;
            b.visible=true;b.alpha=1;b.scaleX=1;b.scaleY=1;
            b.text="CONTINUE";b.enableMe();
            b.mouseEnabled=true;
            if(b.parent)b.parent.setChildIndex(b,b.parent.numChildren-1);
            b.addEventListener(MouseEvent.CLICK,onNativeContinue,false,0,true);attachExitInput(r,b,"reward");
            try{r.mcTip.alpha=1;r.mcTip.visible=true;}catch(e2:Error){}
        }catch(e:Error){status="arena native continue "+e.message;}
    }
    private static function onNativeContinue(e:MouseEvent):void {
        if(phase=="settled"&&!closing)continueResult(screens().screenBattleResult);
    }
    public static function continueResult(screen:Object,forceRank:Boolean=false):Boolean {
        if(phase!="settled")return false;
        if(closing)return true;closing=true;detachExitInput();
        var sm:Object=screens(),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        try {
            // Exactly the stock PvP victory/defeat ceremony. Its own OK
            // button closes the battle; never change rank or award again.
            if((rankedResult && rankBefore!=state.progress && sm.isBattleOpened()) || (forceRank&&rankedResult&&sm.isBattleOpened())) {
                var p:Object=data().myProfile;
                p.lastLadderProgress=rankBefore;p.ladderProgress=state.progress;
                sm.addScreen(C.SCR_LADDER_STATUS);
                sm.screenLadderStatus.refreshScreen();
                var rankScreen:Object=sm.screenLadderStatus;
                if(screen && screen.parent)screen.removeMe();
                attachExitInput(rankScreen,rankScreen.btnClose,"rank");
                var match:uint=id;
                setTimeout(function():void{
                    if(id!=match||phase!="settled"||!closing||closeTransitionStarted||sm.screenLadderStatus!==rankScreen||!rankScreen.parent)return;
                    var b:Object=rankScreen.btnClose;
                    if(b){b.visible=true;b.alpha=1;b.scaleX=1;b.scaleY=1;b.enableMe();b.mouseEnabled=true;attachExitInput(rankScreen,b,"rank");}
                },8000);
                return true;
            }
            closeSettledBattle(sm.screenBattle);if(screen && screen.parent)screen.removeMe();
        }catch(e:Error) {
            status="arena rank ceremony "+e.message;
            try{if(sm.isScreenOpened(C.SCR_LADDER_STATUS))sm.removeScreen(C.SCR_LADDER_STATUS);
                closeSettledBattle(sm.screenBattle);if(screen&&screen.parent)screen.removeMe();}
            catch(closeError:Error){closing=false;status="arena continue "+closeError.message;}
        }
        return true;
    }
    public static function surrender():void { if(phase=="battle")finishState("playerQuit"); }
    // Native surrenderSuccess may branch into its hidden tutorial mission
    // or analytics path after the local loss is already safely committed.
    // Intercept only an actual local regular Arena/ghost surrender, before
    // those unrelated server/tutorial paths can freeze the battle screen.
    public static function surrenderConfirmed(screen:Object):Boolean {
        var sm:Object=screens();
        if(raidPractice||sm.screenBattle!==screen||!((phase=="battle"&&fullCombat(data()))||phase=="settled"))return false;
        // A stale surrender callback must not re-label a committed natural
        // victory/loss, or skip its existing result/ceremony. Only the exact
        // settled playerQuit transaction may open the native rank ceremony once.
        if(phase=="settled"&&(closing||closeTransitionStarted))return true;
        if(phase=="settled"&&settledResult!="playerQuit")return true;
        try {
            if(phase=="battle"&&!finishState("playerQuit"))return false;
            dismissArenaQuitPrompt(sm);
            if(rankedResult){
                closing=true;data().battle_gamePaused=true;
                sm.screenBattleInterfaceTop.disableTimer();
                var match:uint=id;
                // Let native confirmClicked finish its original confirmation
                // epilogue, then show only the original PvP rank ceremony.
                // Voluntary surrender has no reward screen or extra notice.
                setTimeout(function():void{showDeferredSurrenderRank(screen,match);},0);
            }else closeSettledBattle(screen);
        }catch(e:Error){
            status="Arena surrender recovery: "+e.message;
            if(phase=="settled"&&rankedResult&&settledResult=="playerQuit"){
                closing=true;var retryMatch:uint=id;
                setTimeout(function():void{showDeferredSurrenderRank(screen,retryMatch);},0);
            }else if(phase=="settled")closeSettledBattle(screen);
            else {var failedMatch:uint=id;setTimeout(function():void{
                if(phase=="battle"&&id==failedMatch&&sm.screenBattle===screen)
                    sm.screenConfirmation.displayCustomMessage("Could not save result. Try again.");
            },0);}
        }
        return true;
    }
    private static function dismissArenaQuitPrompt(sm:Object):void {
        try {
            var C:Object=screenClass();
            if(!sm.isScreenOpened(C.SCR_CONFIRMATION)||!sm.screenConfirmation)return;
            var question:String=sm.screenConfirmation.getQuestionOrNotificationType();
            if(question=="quitBattleVSComputer"||question=="quitBattleVSPlayer")
                sm.removeScreen(C.SCR_CONFIRMATION);
        }catch(e:Error){status="Arena stale quit prompt: "+e.message;}
    }
    private static function surrenderRankCurrent(screen:Object,match:uint):Boolean {
        var sm:Object=screens(),C:Object=screenClass();
        return phase=="settled"&&settledResult=="playerQuit"&&rankedResult&&id==match&&closing&&!closeTransitionStarted&&
            screen&&screen.parent&&sm.screenBattle===screen&&!sm.isScreenOpened(C.SCR_LADDER_STATUS);
    }
    private static function showDeferredSurrenderRank(screen:Object,match:uint):void {
        if(!surrenderRankCurrent(screen,match))return;
        var sm:Object=screens(),C:Object=screenClass();
        // Never overwrite or remove an unrelated native dialog. The guard
        // cancels this callback if its settled match no longer owns battle.
        if(sm.isScreenOpened(C.SCR_CONFIRMATION)||sm.isScreenOpened(C.SCR_YES_NO_POPUP)||sm.isScreenOpened(C.SCR_DISPLAY_REWARD)){
            setTimeout(function():void{showDeferredSurrenderRank(screen,match);},250);return;
        }
        // Native rank status animates actual loss of stars; protected ranks
        // remain unchanged. Its native OK closes the battle exactly once.
        closing=false;continueResult(null,true);
    }
    public static function returnLobby(dm:Object):Boolean {
        if(phase!="settled") return false;
        LocalArenaTurnClock.clear();
        restore(dm.myProfile);dm.myProfile.ladderProgress=state.progress;LocalArenaEconomy.sync(dm);dm.saveGuestData("local arena return");flush(dm);
        var wasRaid:Boolean=raidPractice;
        if(teamCount>1)dm.battleMechsPerPlayer=1;
        detachSearchInput();detachExitInput();closeTransitionStarted=false;
        LocalArenaTactics.reset();
        phase="";id=0;parts=null;teamParts=null;searchPreviews=null;previewIndex=0;ownPickSlots=null;enemyPickSlots=null;teamCount=1;transitionPractice=false;pendingBattleStart=null;pending=null;saved=null;prepared=false;ranked=true;raidPractice=false;ghostNick=null;settledResult="";settledAt=NaN;closing=false;searchVS=null;nativeVSOpening=false;
        if(wasRaid)screens().screenTransitionsManager.mainMenu(true);
        else screens().screenTransitionsManager.multiplayerLadderClicked(true,false);
        return true;
    }
}
}
