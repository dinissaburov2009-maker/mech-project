package {
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
import flash.utils.clearTimeout;

// Native PvP bot timer: continuous 30 seconds with original first-turn +2.
// Local Arena still uses the guest PVE engine for its inventory and combat.
// Never switch gameType or open the server path merely to run the clock.
public class LocalArenaTurnClock {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var owner:Object, top:Object;
    private static var turn:Number=0, playerID:Number=0;
    private static var pending:Boolean=false, consumed:Boolean=false;
    // Occasional native quick-chat bubbles from the simulated ranked rival.
    // UI only: never inject an AI action, taunt animation, packet, replay or
    // gameplay state. Use the existing native turn-start hook and cancel at
    // each new turn/terminal; no extra per-frame polling.
    private static var reactionTimer:uint=0,reactionMatch:uint=0,reactionObserved:Number=0,
        reactionCount:int=0,reactionLast:Number=-100,previousEnemyHP:Number=NaN,previousEnemySlot:Number=0;
    public static var status:String="local arena turn clock idle";
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function scoped(battle:Object):Boolean {
        return battle && LocalArenaMatch.battleRunning && LocalArenaMatch.competitiveHud(data()) && screens().screenBattle===battle;
    }
    private static function cancelReaction():void {
        if(reactionTimer)clearTimeout(reactionTimer);reactionTimer=0;
    }
    private static function resetReaction():void {
        cancelReaction();reactionMatch=0;reactionObserved=0;reactionCount=0;reactionLast=-100;
        previousEnemyHP=NaN;previousEnemySlot=0;
    }
    private static function reactionRoll(matchID:uint,turnNumber:Number,salt:int):int {
        var x:uint=uint(Number(matchID)+uint(turnNumber*196613)+uint(Number(salt)*104729)+1);
        x^=x<<13;x^=x>>>17;x^=x<<5;return int(x&0x7fffffff);
    }
    private static function reactionKey(matchID:uint,turnNumber:Number,previousHP:Number,hp:Number,sameSlot:Boolean):String {
        if(!matchID||!isFinite(turnNumber)||turnNumber<1||turnNumber!=Math.floor(turnNumber)||!isFinite(hp)||hp<=0)return null;
        var roll:int=reactionRoll(matchID,turnNumber,1)%100;
        if(turnNumber<=2&&roll<25)return "taunt_welcome"+(1+reactionRoll(matchID,turnNumber,2)%3);
        if(!sameSlot||!isFinite(previousHP)||previousHP<=0)return null;
        var damage:Number=previousHP-hp;
        if(damage>=Math.max(30,previousHP*.08)&&roll<36)return "taunt_gg"+(1+reactionRoll(matchID,turnNumber,3)%2);
        if(damage<=0&&roll<7)return "taunt_comeOn"+(1+reactionRoll(matchID,turnNumber,4)%3);
        return null;
    }
    private static function reactionScope(battle:Object,dm:Object,sm:Object,matchID:uint,turnNumber:Number,expectedTop:Object):Boolean {
        return matchID!=0&&matchID==LocalArenaMatch.replayCaptureID()&&scoped(battle)&&
            owner===battle&&turn==turnNumber&&battle.currentTurn==turnNumber&&
            battle.currentPlayerID==dm.LOCAL_OPPONENT_ID&&playerID==dm.LOCAL_OPPONENT_ID&&
            !battle.isFinishMoveActive&&battle.parent&&dm.myProfile&&dm.myProfile.allowBattleChatMessages===true&&
            expectedTop&&expectedTop.parent&&sm.screenBattleInterfaceTop===expectedTop&&
            !sm.screenBlack.isActive()&&
            !sm.isScreenOpened(getDefinitionByName(PKG+"BMScreensManager").SCR_CONFIRMATION)&&
            !sm.isScreenOpened(getDefinitionByName(PKG+"BMScreensManager").SCR_BATTLE_RESULT);
    }
    private static function observeReaction(battle:Object,dm:Object,sm:Object):void {
        var matchID:uint=LocalArenaMatch.replayCaptureID(),turnNumber:Number=battle.currentTurn;
        if(!matchID){resetReaction();return;}
        if(!isFinite(turnNumber)||turnNumber<1||turnNumber!=Math.floor(turnNumber))return;
        if(matchID!=reactionMatch){resetReaction();reactionMatch=matchID;}
        if(turnNumber<=reactionObserved)return;
        cancelReaction();reactionObserved=turnNumber;
        var enemy:Object=dm.playersData[dm.LOCAL_OPPONENT_ID],own:Object=dm.playersData[dm.LOCAL_PLAYER_ID];
        if(!enemy||!own)return;
        // The native turn-start hook is AFTER AP reset. Read actual live HP
        // and selected mech; compare only the same opposing mech between the
        // start of the guest turn and the following rival turn.
        var hp:Number=Number(enemy.HP),slot:Number=Number(enemy.selectedMechID);
        if(battle.currentPlayerID==dm.LOCAL_PLAYER_ID){
            previousEnemyHP=hp;previousEnemySlot=slot;return;
        }
        var previous:Number=previousEnemyHP,same:Boolean=slot>0&&slot==previousEnemySlot;
        previousEnemyHP=NaN;previousEnemySlot=0;
        if(!reactionScope(battle,dm,sm,matchID,turnNumber,top)||reactionCount>=2||turnNumber-reactionLast<4)return;
        var key:String=reactionKey(matchID,turnNumber,previous,hp,same);
        if(!key)return;
        var expectedTop:Object=top,expectedEnemy:Number=Number(enemy.battlePlayerID);
        if(!isFinite(expectedEnemy)||expectedEnemy==Number(own.battlePlayerID))return;
        var timerToken:uint=0;
        timerToken=setTimeout(function():void {
            if(reactionTimer!=timerToken)return;
            reactionTimer=0;
            try {
                if(!reactionScope(battle,dm,sm,matchID,turnNumber,expectedTop)||reactionCount>=2||turnNumber-reactionLast<4)return;
                if(!dm.playersData[dm.LOCAL_OPPONENT_ID]||Number(dm.playersData[dm.LOCAL_OPPONENT_ID].battlePlayerID)!=expectedEnemy)return;
                if(expectedTop.mcPlayer2ChatBubble&&expectedTop.mcPlayer2ChatBubble.messageActive())return;
                var language:Object=Object(getDefinitionByName(PKG+"BMLanguageManager")).getInstance();
                var message:String=language.getText(key);
                if(!message||message==key)return;
                // Exact native rival chat bubble and censorship/sound path.
                // Do not call activateTaunt: its animation/tooltip flags can
                // affect an in-flight action.
                reactionCount++;reactionLast=turnNumber;
                expectedTop.sendMessageSuccess(message,expectedEnemy);
            }catch(e:Error){trace("Local rival quick chat",e.message);}
        },350+reactionRoll(matchID,turnNumber,5)%650);
        reactionTimer=timerToken;
    }
    public static function clear():void {
        resetReaction();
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
        }catch(e:Error){clear();status="arena clock start "+e.message;return;}
        try{observeReaction(battle,dm,sm);}catch(reactionError:Error){trace("Local rival quick chat",reactionError.message);}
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
