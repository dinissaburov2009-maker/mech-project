// Native captured-map practice route. Only validated offline captures are selectable.
package {
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
public class LocalRaidMapPilot {
    public static const FIRST_CLEAR_PRESENTATION:Boolean=false;
    private static var renderingWeekly:Boolean=false;
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const MAP:String="net.battleMechsMulti.screens.missionBaseMap.";
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function note(msg:String):void {screens().screenConfirmation.displayCustomMessage(msg);}
    public static function open(screen:Object,capture:Object):void {openInternal(screen,capture,null);}
    public static function openVisual(screen:Object,key:String):void {
        if(!LocalRaidPanel.visualEnabled()||!key){note("Visual Raid LAB unavailable");return;}
        openInternal(screen,null,key);
    }
    public static function openWeekly(screen:Object,expected:Object):void {
        var dm:Object=data(),sm:Object=screens();
        try {
            if(!LocalRaidWeeklyNativeStore.ENABLED||LocalArenaMatch.active||sm.isBattleOpened()||
               sm.screenRaidBattle!==screen||!sm.isScreenOpened("screenRaidBattle")||
               sm.isScreenOpened("screenConfirmation")||sm.isScreenOpened("screenRaidClaimReward")||sm.screenBlack.isActive()||
               Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())throw Error("Finish the current activity first");
            var a:Object=dm.guestSharedObject.data.mechLocalArena;
            if(a&&a.pending&&(!(a.pending is Array)||a.pending.length))throw Error("Finish the current local match first");
            var S:Class=getDefinitionByName(MAP+"BMMissionMechStats") as Class,M:Class=getDefinitionByName(MAP+"BMMissionServerToClientStats") as Class;
            var cur:Object=LocalRaidMapSession.weeklyStatus(dm,S,M);
            if(!expected||expected.week!==cur.week||expected.day!==cur.day||expected.tier!==cur.tier||
               expected.revision!==cur.revision||expected.pending!==cur.pending)throw Error("Local Raid changed; reopen the menu");
            if(cur.incompatible){
                sm.screenConfirmation.displayCustomYesNoQuestion("Equipment changed. Discard only the saved local weekly Raid attempt? No reward.",function(yes:Boolean):void {
                    if(!yes)return;
                    try{
                        if(LocalArenaMatch.active||sm.isBattleOpened()||sm.screenRaidBattle!==screen||
                           !sm.isScreenOpened("screenRaidBattle")||Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())
                            throw Error("Finish current activity first");
                        var pendingArena:Object=dm.guestSharedObject.data.mechLocalArena;
                        if(pendingArena&&pendingArena.pending&&(!(pendingArena.pending is Array)||pendingArena.pending.length))
                            throw Error("Finish current local match first");
                        if(!LocalRaidMapSession.discardWeeklyIncompatible(dm,cur,S,M))throw Error("Saved local Raid changed; nothing discarded");
                        LocalRaidPanel.refreshAfterDiscard(screen);
                    }catch(failure:Error){note(failure.message);}
                });
                return;
            }
            if(!cur.pending&&!cur.canStart)throw Error("Local Raid settlement day");
            if(!LocalRaidMapSession.resumeWeekly(dm,S,M))LocalRaidMapSession.beginWeekly(dm,S,M);
            LocalRaidMapSession.checkpointError=function(msg:String):void {note("Local weekly Raid checkpoint retained: "+msg);};
            sm.screenRaidMenu.newMissionCreated();
        }catch(e:Error){note(e.message);}
    }
    private static function openInternal(screen:Object,capture:Object,key:String):void {
        var dm:Object=data(),sm:Object=screens();
        try {
            if(LocalArenaMatch.active||sm.isBattleOpened()||sm.screenRaidBattle!==screen||!sm.isScreenOpened("screenRaidBattle")||
                Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())throw Error("Finish the current activity first");
            // No in-flight Arena reservation may coexist with a native Raid map.
            var a:Object=dm.guestSharedObject.data.mechLocalArena;
            if(a&&a.pending&&(!(a.pending is Array)||a.pending.length))throw Error("Finish the current local match first");
            var S:Class=getDefinitionByName(MAP+"BMMissionMechStats") as Class,M:Class=getDefinitionByName(MAP+"BMMissionServerToClientStats") as Class;
            var proof:String=key?LocalRaidMapSession.visualIncompatible(dm,key,S,M):LocalRaidMapSession.incompatible(dm,capture,S,M);
            if(proof!==null){
                sm.screenConfirmation.displayCustomYesNoQuestion("Your mech equipment changed. Discard only the saved Raid practice? Campaign, items and rewards stay unchanged.",function(yes:Boolean):void {
                    if(!yes)return;
                    try {
                        if(LocalArenaMatch.active||sm.isBattleOpened()||sm.screenRaidBattle!==screen||
                            !sm.isScreenOpened("screenRaidBattle")||Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())
                            throw Error("Finish the current activity first");
                        var pendingArena:Object=dm.guestSharedObject.data.mechLocalArena;
                        if(pendingArena&&pendingArena.pending&&(!(pendingArena.pending is Array)||pendingArena.pending.length))
                            throw Error("Finish the current local match first");
                        if(!(key?LocalRaidMapSession.discardVisualIncompatible(dm,key,proof,S,M):LocalRaidMapSession.discardIncompatible(dm,capture,proof,S,M)))
                            throw Error("Saved Raid practice changed; nothing discarded");
                        LocalRaidPanel.refreshAfterDiscard(screen);
                        note("Saved Raid practice discarded. Tap Map Practice to start again.");
                    }catch(failure:Error){note(failure.message);}
                });
                return;
            }
            if(key){
                if(!LocalRaidMapSession.resumeVisualPractice(dm,key,S,M))LocalRaidMapSession.beginVisualPractice(dm,key,S,M);
            }else if(!LocalRaidMapSession.resume(dm,capture,S,M))LocalRaidMapSession.begin(dm,capture,S,M);
            LocalRaidMapSession.checkpointError=function(msg:String):void {note("Raid practice checkpoint retained: "+msg);};
            sm.screenRaidMenu.newMissionCreated();
        }catch(e:Error){note(e.message);}
    }
    // Native local game type hides Quit after the first turn. Scope the
    // existing post-enable hook to our explicitly owned practice map only.
    public static function showQuit():void {
        var dm:Object=data();
        if(LocalRaidMapSession.owns(dm)&&!LocalRaidMapSession.isSettled(dm)&&
            dm.battleType==="mission"&&dm.player2PlayerID==dm.LOCAL_OPPONENT_ID&&screens().isBattleOpened())
            screens().screenBattleInterfaceTop.btnQuit.visible=true;
    }
    public static function bossUsesLegacy(dm:Object):Boolean {
        return dm.computerMechStructures==null&&!LocalRaidMapSession.owns(dm);
    }
    // Native setPrizes is presentation-only; the existing [] mission
    // settlement remains authoritative and adds zero currency. Recursion
    // guard allows exactly one stock render with the already credited values.
    public static function showEarnedPrizes(screen:Object):Boolean {
        if(!FIRST_CLEAR_PRESENTATION||renderingWeekly||!LocalRaidWeeklyNativeStore.ENABLED)return false;
        var dm:Object=data(),sm:Object=screens();
        if(!screen||sm.screenBattleResult!==screen||!sm.isScreenOpened("screenBattleResult"))return false;
        var tx:Object=LocalRaidMapSession.committedWeeklyDisplay(dm,true);
        if(!tx)return false;
        var reward:Object=null;
        renderingWeekly=true;
        try{
            var R:Class=getDefinitionByName("net.battleMechsMulti.data.BMRewardData") as Class;
            reward=new R({gold:tx.receipt.gold,tokens:tx.receipt.tokens});
            LocalRaidPrepaidRewards.armFirst(reward,tx);
            // Stock BMScreenBattleResult only opens giveRewardPopup if
            // items, boxes or fragments are present; armFirst forbids them.
            // No call to giveRewardPopup, no reward credit or native save.
            screen.setPrizes(reward.gold,0,0,0,reward);
            return true;
        }catch(e:Error){trace("Saved Raid reward display unavailable: "+e.message);}
        finally{if(reward)LocalRaidPrepaidRewards.clear(reward);renderingWeekly=false;}
        return false;
    }
    public static function displayedScore():uint {
        if(!FIRST_CLEAR_PRESENTATION||!LocalRaidWeeklyNativeStore.ENABLED)return 0;
        var dm:Object=data(),sm:Object=screens();
        if(!sm.isScreenOpened("screenBattleResult"))return 0;
        var tx:Object=LocalRaidMapSession.committedWeeklyDisplay(dm);
        return tx?uint(tx.result.score):0;
    }
    public static function win(map:Object):Boolean {
        var dm:Object=data();if(!LocalRaidMapSession.owns(dm))return false;
        if(LocalRaidMapSession.isSettled(dm))return true;
        try {
            if(LocalRaidMapSession.settle(dm,"win",map.getEnemiesTotal(),map.getEnemiesRemained())){
                map.missionCompletedSuccess([],null);return true;
            }
            // Never fabricate a full clear if original allows an early boss.
            if(LocalRaidMapSession.settle(dm,"abort"))map.missionAborted(0,0,null);
            else note("Captured map completion could not be verified.");
        }catch(e:Error){note("Raid checkpoint not saved. Restart to recover your last stable map.");}
        return true;
    }
    public static function abort(map:Object):Boolean {
        var dm:Object=data();if(!LocalRaidMapSession.owns(dm))return false;
        if(LocalRaidMapSession.isSettled(dm))return true;
        setTimeout(function():void {
            try {
                if(!LocalRaidMapSession.owns(dm)||LocalRaidMapSession.isSettled(dm))return;
                screens().removeScreen("screenConfirmation");
                if(LocalRaidMapSession.settle(dm,dm.myProfile.missionMechsAlive()>0?"abort":"loss"))map.missionAborted(0,0,null);
                else note("Raid abort could not be saved.");
            }catch(e:Error){note("Raid checkpoint not saved. Restart to recover your last stable map.");}
        },1);
        return true;
    }
}
}
