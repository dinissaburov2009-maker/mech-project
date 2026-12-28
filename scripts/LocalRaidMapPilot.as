// Native captured-map LAB route only. Keep the public offline practice entry
// untouched unless the separate build flag deliberately enables this pilot.
package {
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
public class LocalRaidMapPilot {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const MAP:String="net.battleMechsMulti.screens.missionBaseMap.";
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function note(msg:String):void {screens().screenConfirmation.displayCustomMessage(msg);}
    public static function open(screen:Object,capture:Object):void {
        var dm:Object=data(),sm:Object=screens();
        try {
            if(LocalArenaMatch.active||sm.isBattleOpened()||sm.screenRaidBattle!==screen||!sm.isScreenOpened("screenRaidBattle")||
                Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())throw Error("Finish the current activity first");
            // No in-flight Arena reservation may coexist with a native Raid map.
            var a:Object=dm.guestSharedObject.data.mechLocalArena;
            if(a&&a.pending&&(!(a.pending is Array)||a.pending.length))throw Error("Finish the current local match first");
            var S:Class=getDefinitionByName(MAP+"BMMissionMechStats") as Class,M:Class=getDefinitionByName(MAP+"BMMissionServerToClientStats") as Class;
            if(!LocalRaidMapSession.resume(dm,capture,S,M))LocalRaidMapSession.begin(dm,capture,S,M);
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
