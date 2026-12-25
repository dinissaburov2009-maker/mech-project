package {
import flash.utils.getDefinitionByName;

// Native PvP bot timer: continuous 30 seconds with original first-turn +2.
// Local Arena still uses the guest PVE engine for its inventory and combat.
// Never switch gameType or open the server path merely to run the clock.
public class LocalArenaTurnClock {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var owner:Object, top:Object;
    private static var turn:Number=0, playerID:Number=0;
    private static var pending:Boolean=false, consumed:Boolean=false;
    public static var status:String="local arena turn clock idle";
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function scoped(battle:Object):Boolean {
        return battle && LocalArenaMatch.battleRunning && LocalArenaMatch.competitiveHud(data()) && screens().screenBattle===battle;
    }
    public static function clear():void {
        if(top)try {top.disableTimer();top.stopAndResetDelayTimer();}catch(e:Error){}
        owner=null; top=null; turn=0; playerID=0; pending=false;consumed=true;
    }
    public static function start(battle:Object):void {
        if(!scoped(battle))return;
        try {
            var dm:Object=data(),sm:Object=screens();
            owner=battle;top=sm.screenBattleInterfaceTop;turn=battle.currentTurn;playerID=battle.currentPlayerID;
            pending=false;consumed=false;
            if(!dm.battleData.general)dm.battleData.general={};
            // Exactly the original local GAME_TYPE_PVP initialization values.
            dm.battleData.general.secondsInTurn=30;
            dm.battleData.general.firstTurnSecondsAddon=2;
            top.stopAndResetDelayTimer();top.activateClock(turn);
            status="local arena clock turn "+turn;
        }catch(e:Error){clear();status="arena clock start "+e.message;}
    }
    private static function matches(battle:Object):Boolean {
        return owner===battle && battle.currentTurn==turn && battle.currentPlayerID==playerID;
    }
    // Native clock expiry occurs independently of UI/action animation. As in
    // original PvP bot combat, only the human/client turn is consumed locally.
    // If an action is animating, defer until the next real action/input boundary.
    public static function expired(battle:Object):Boolean {
        if(!scoped(battle))return false;
        if(!matches(battle)||consumed||pending)return true;
        var dm:Object=data(),sm:Object=screens();
        if(playerID!=dm.player1PlayerID||battle.isFinishMoveActive){consumed=true;return true;}
        pending=true;
        if(sm.screenBattleInterfaceBottom&&sm.screenBattleInterfaceBottom.isEnabled())boundary(battle);
        return true;
    }
    public static function boundary(battle:Object):Boolean {
        if(!scoped(battle)||!matches(battle)||!pending||consumed||battle.isFinishMoveActive)return false;
        var dm:Object=data();
        if(playerID!=dm.player1PlayerID)return false;
        var p:Object=dm.playersData[playerID];
        var ap:Number=p?Number(p.AP):0;
        if(!isFinite(ap)||ap<=0||ap!=Math.floor(ap)||ap>Number(p.APMax)) {pending=false;consumed=true;return false;}
        // Reserve consumption before callbacks: timerNotice can itself trigger
        // enableInterface while cancelling a movement-selection overlay.
        pending=false;consumed=true;
        // Queue the original native action first; if that unexpectedly fails,
        // never leave the player interface locked by a timer notice with no action.
        try {battle.shutDownLocally(ap);}
        catch(e:Error){status="arena clock expiry "+e.message;return false;}
        try {battle.timerNotice();}
        catch(noticeError:Error){status="arena clock notice "+noticeError.message;}
        status="local arena timed out turn "+turn+" AP "+ap;
        return true;
    }
}
}
