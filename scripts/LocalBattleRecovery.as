package {
import flash.display.Sprite;
import flash.display.DisplayObjectContainer;
import flash.events.MouseEvent;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
import flash.utils.clearTimeout;

// A local-only escape hatch for a stalled native action. Never invent
// damage, a win, an opponent move, or a score; use the game's own
// releaseFromError() only after prolonged unchanged battle state and a tap.
public class LocalBattleRecovery {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var timer:uint;
    private static var last:String;
    private static var since:Number;
    private static var button:Sprite;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function sc():Object {return getDefinitionByName(PKG+"BMScreensManager");}
    public static function start():void {stop();since=new Date().time;timer=setTimeout(check,5000);}
    public static function stop():void {if(timer)clearTimeout(timer);timer=0;last=null;remove();}
    private static function remove():void {if(button&&button.parent)button.parent.removeChild(button);button=null;}
    private static function signature(b:Object,dm:Object):String {
        var t:Object=b.getBattleTurnData();
        if(!t)return null;
        var a:Array=[b.currentTurn,b.currentPlayerID];
        for each(var id:Number in [dm.player1PlayerID,dm.player2PlayerID]) {
            a.push(t.get_selectedMechID(id),t.get_AP(id),t.get_HP(id),t.get_energy(id),t.get_heat(id),
                   t.get_step(id),t.get_droneFired(id),t.get_droneActive(id));
        }
        return a.join("|");
    }
    private static function eligible(sm:Object,b:Object,dm:Object):Boolean {
        return LocalArenaMatch.battleRunning && dm.player1PlayerID==dm.LOCAL_PLAYER_ID &&
            b && b.parent && !b.isFinishMoveActive && sm.screenBattleInterfaceBottom &&
            !sm.screenBattleInterfaceBottom.isEnabled() && !sm.screenBlack.isActive() &&
            !sm.isScreenOpened(sc().SCR_CONFIRMATION) && !sm.isScreenOpened(sc().SCR_BATTLE_RESULT) &&
            !sm.isScreenOpened(sc().SCR_BATTLE_OPTIONS);
    }
    private static function check():void {
        timer=0;if(!LocalArenaMatch.battleRunning){stop();return;}
        try {
            var sm:Object=screens(),b:Object=sm.screenBattle,dm:Object=data(),now:Number=new Date().time;
            var sig:String=eligible(sm,b,dm)?signature(b,dm):null;
            if(!sig||sig!=last){last=sig;since=now;remove();}
            else if(now-since>=60000&&!button)show(b);
        }catch(e:Error){last=null;since=new Date().time;remove();}
        timer=setTimeout(check,5000);
    }
    private static function show(b:Object):void {
        var c:DisplayObjectContainer=b as DisplayObjectContainer;
        button=new Sprite();button.graphics.lineStyle(2,0xF5D17A);button.graphics.beginFill(0x102B43);
        button.graphics.drawRoundRect(0,0,234,37,8);button.graphics.endFill();button.x=283;button.y=112;button.buttonMode=true;
        var t:TextField=new TextField();t.defaultTextFormat=new TextFormat("_sans",14,0xFFFFFF,true,null,null,null,null,"center");
        t.text="STUCK? RESUME ACTION";t.width=234;t.height=25;t.y=7;t.mouseEnabled=false;button.addChild(t);
        button.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void {
            event.stopImmediatePropagation();
            try {
                var sm:Object=screens(),dm:Object=data();
                if(eligible(sm,b,dm)&&signature(b,dm)==last&&new Date().time-since>=60000) {
                    remove();last=null;since=new Date().time;b.releaseFromError();
                }
            }catch(e:Error){remove();}
        });
        c.addChild(button);
    }
}
}
