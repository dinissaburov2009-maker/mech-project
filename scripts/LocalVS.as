package {
import flash.utils.Dictionary;
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
import flash.utils.clearTimeout;

// A local mission already has both native mech structures before the VS screen.
// Normally its existing animation invokes the continuation in about two seconds.
// If the animation/asset callback never arrives, recover once after a long wait;
// never bypass working native animations or change online/replay flows.
public class LocalVS {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var pending:Dictionary=new Dictionary(true);
    public static var status:String="VS idle";
    public static function wrap(screen:Object,callback:Function):Function {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        if(!callback || (dm.battleType!="mission" && !(dm.battleType=="regular" && LocalArenaMatch.active)) || dm.player1PlayerID!=dm.LOCAL_PLAYER_ID ||
           dm.player2PlayerID!=dm.LOCAL_OPPONENT_ID || dm.raidData.isRaidInProgress()) return callback;
        var screens:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
        var sm:Object=getDefinitionByName(PKG+"BMScreensManager");
        var old:Object=pending[screen];
        if(old) { old.done=true;clearTimeout(old.timer); }
        var state:Object={done:false,timer:0};
        pending[screen]=state;
        status="VS waiting";
        var once:Function=function():void {
            if(state.done) return;
            state.done=true; clearTimeout(state.timer);delete pending[screen];
            status="VS native";
            callback();
        };
        state.timer=setTimeout(function():void {
            if(state.done) return;
            try {
                if(pending[screen]!==state || !screen.parent || screens.screenVS!==screen ||
                   !screens.isScreenOpened(sm.SCR_VS) || screens.isScreenOpened(sm.SCR_BATTLE) ||
                   (dm.battleType!="mission" && !(dm.battleType=="regular" && LocalArenaMatch.active)) || dm.player1PlayerID!=dm.LOCAL_PLAYER_ID ||
                   dm.player2PlayerID!=dm.LOCAL_OPPONENT_ID || dm.raidData.isRaidInProgress()) {
                    state.done=true;delete pending[screen];return;
                }
                var enemy:Object=dm.playersData[dm.player2PlayerID];
                var own:Object=dm.playersData[dm.player1PlayerID];
                if(!enemy || !enemy.mechStructures[1] || !enemy.mechStructures[1].torso ||
                   !enemy.mechStructures[1].leg || !own) {
                    state.done=true;delete pending[screen];status="VS no prepared opponent";return;
                }
                once();
                if(screens.isScreenOpened(sm.SCR_BATTLE) && screens.isScreenOpened(sm.SCR_VS) && screens.screenVS===screen) screen.removeMe();
                status="VS recovered";
            } catch(e:Error) { status="VS recovery "+e.message; }
        },15000);
        return once;
    }
}
}
