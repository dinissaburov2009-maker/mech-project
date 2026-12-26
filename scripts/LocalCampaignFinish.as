package {
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
import flash.utils.clearTimeout;

// First-clear boss FINISH announcement recovery on the local Android client.
// The native lethal path has already marked the final opponent defeated.
// Never select a finish action, destroy a mech, or settle a reward here.
public class LocalCampaignFinish {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var pending:Object;
    private static var timer:uint;
    private static var status:String="idle";
    private static var arms:int;
    private static var checks:int;
    private static var earlys:int;
    private static var selected:Object;
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object{return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static var rejected:String="";
    private static function no(reason:String):Boolean {rejected=reason;return false;}
    private static function eligible(dm:Object,b:Object,waitingRequired:Boolean=true):Boolean {
        rejected="";
        if(!dm||!b)return no("no battle");
        if(!b.parent)return no("battle parent");
        if(!dm.runAsMobile)return no("not mobile");
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID)return no("not guest");
        if(!dm.playingVSComputer)return no("not computer");
        if(dm.battleType!="mission"||dm.battleSubType!="boss")return no("not boss mission");
        if(!dm.myProfile)return no("no profile");
        if(dm.raidData.isRaidInProgress()||LocalArenaMatch.active)return no("raid/arena");
        if(Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())return no("tutorial");
        if(waitingRequired&&!b.isWaitingForFinishMove())return no("not waiting");
        if(b.currentPlayerID!=dm.player1PlayerID)return no("not player turn");
        var p:Object=dm.myProfile,story:int=p.currentStoryID;
        if([0,1,3].indexOf(story)<0)return no("story");
        if(p.missionID<=0||p.missionID!=p.currentMissionSlot+1)return no("mission id");
        if(p.getCurrentMissionProgress(story)!="c")return no("not first clear");
        var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,p.currentMissionSlot);
        if(!loc||!loc.bossID)return no("no boss location");
        var opponent:Object=b.mechBattleDatas[b.getMechSlot(dm.player2PlayerID)];
        if(!(opponent!=null&&isFinite(Number(opponent.HP))&&opponent.HP<=0))return no("opponent HP");
        return true;
    }
    private static function tokenMatches(t:Object,dm:Object,b:Object):Boolean {
        var p:Object=dm.myProfile;
        return t&&t.battle===b&&t.id==p.missionID&&t.story==p.currentStoryID&&
            t.mode==p.currentMissionMode&&t.turn==b.currentTurn;
    }
    private static function stop():void {
        if(timer)clearTimeout(timer);timer=0;pending=null;
    }
    // Called only at the native activateFinishBackgroundDarkness() boundary,
    // after _waitingForFinishMove=true, before native interface hiding.
    public static function arm(b:Object):void {
        try {
            var dm:Object=data();
            ++arms;status="arm";
            if(!eligible(dm,b)){status="arm rejected "+rejected;return;}
            if(tokenMatches(pending,dm,b)||tokenMatches(selected,dm,b))return;
            stop();
            var p:Object=dm.myProfile,t:Object={battle:b,id:p.missionID,story:p.currentStoryID,
                mode:p.currentMissionMode,turn:b.currentTurn,tries:0};
            pending=t;status="armed";timer=setTimeout(function():void{check(t);},6000);
        }catch(e:Error){status="arm error "+e.message;trace("Campaign finish arm",e.message);}
    }
    // Earlier native definite-lethal FINISH boundary. activateDefeated()
    // is immediately followed by _waitingForFinishMove=true. Defer until
    // native execution returns; never manufacture that state or choose.
    public static function armEarly(view:Object):void {
        try {
            var dm:Object=data(),b:Object=screens().screenBattle;
            if(!dm||dm.battleType!="mission"||dm.battleSubType!="boss")return;
            ++earlys;
            if(!eligible(dm,b,false)||!b.isFinishMoveActive){status="early rejected "+rejected;return;}
            var opponent:Object=b.mechBattleDatas[b.getMechSlot(dm.player2PlayerID)];
            if(!opponent||opponent.mechView!==view){status="early view mismatch";return;}
            var p:Object=dm.myProfile,t:Object={battle:b,id:p.missionID,story:p.currentStoryID,mode:p.currentMissionMode,turn:b.currentTurn};
            status="early";
            setTimeout(function():void{
                try {
                    var current:Object=screens().screenBattle,d:Object=data();
                    if(!tokenMatches(t,d,current)||tokenMatches(selected,d,current)||tokenMatches(pending,d,current))return;
                    if(eligible(d,current))arm(current);else status="early rejected "+rejected;
                }catch(e:Error){status="early callback "+e.message;}
            },500);
        }catch(e:Error){status="early error "+e.message;}
    }
    // The chosen native finisher may continue through several animations.
    // Cancel our retry before that method runs, even if its UI is now hidden.
    public static function chosen(b:Object):void {
        try {
            var dm:Object=data(),p:Object=dm.myProfile;
            if(eligible(dm,b))selected={battle:b,id:p.missionID,story:p.currentStoryID,mode:p.currentMissionMode,turn:b.currentTurn};
        }catch(e:Error){}
        if(pending&&pending.battle===b){status="chosen";stop();}
    }
    private static function ready(bottom:Object):Boolean {
        if(!bottom||bottom.interfaceType!="finish"||!bottom.isEnabled())return false;
        var button:Object=bottom.getButtonByName("finish",1);
        return button!=null&&button.parent!=null&&button.visible&&button.buttonCore&&button.buttonCore.isButtonEnabled();
    }
    // Scoped internal LAB diagnostic; read only, never advances battle.
    public static function diagnostic():String {
        try {
            var dm:Object=data(),sm:Object=screens(),b:Object=sm.screenBattle,p:Object=dm.myProfile;
            if(!b||dm.battleType!="mission"||dm.battleSubType!="boss"||!p)return "";
            var o:Object=b.mechBattleDatas[b.getMechSlot(dm.player2PlayerID)];
            var top:Object=sm.screenBattleInterfaceTop,bot:Object=sm.screenBattleInterfaceBottom;
            var c:Object=getDefinitionByName(PKG+"BMScreensManager");
            return "\nFIN "+status+" e"+earlys+" a"+arms+" c"+checks+" W"+int(b.isWaitingForFinishMove())+" A"+int(b.isFinishMoveActive)+" HP"+(o?o.HP:"?")+
                " turn"+b.currentTurn+" p"+b.currentPlayerID+"/"+dm.player1PlayerID+" local"+dm.LOCAL_PLAYER_ID+" mob"+int(dm.runAsMobile)+
                " parent"+int(b.parent!=null)+" slot"+p.currentMissionSlot+" id"+p.missionID+" progress"+p.getCurrentMissionProgress(p.currentStoryID)+
                " clip"+(top&&top.mcFinishMove?top.mcFinishMove.currentFrame:"?")+" bottom"+(bot?bot.interfaceType+"/"+int(bot.isEnabled()):"?")+
                " confirm"+int(sm.isScreenOpened(c.SCR_CONFIRMATION))+" black"+int(sm.screenBlack.isActive())+" tutorial"+int(Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive());
        }catch(e:Error){return "\nFIN " + status+" diagnostic error "+e.message;}
        return "";
    }
    private static function check(t:Object):void {
        if(t!==pending)return;
        timer=0;++t.tries;++checks;status="check "+t.tries;
        try {
            var sm:Object=screens(),b:Object=sm.screenBattle,dm:Object=data();
            if(!eligible(dm,b)||!tokenMatches(t,dm,b)){status="check rejected "+rejected+"/token";stop();return;}
            var top:Object=sm.screenBattleInterfaceTop,bottom:Object=sm.screenBattleInterfaceBottom;
            if(ready(bottom)){status="native ready";stop();return;}
            var C:Object=getDefinitionByName(PKG+"BMScreensManager");
            if(!top||!bottom||!top.parent||!bottom.parent||sm.screenBlack.isActive()||
               sm.isScreenOpened(C.SCR_CONFIRMATION)||sm.isScreenOpened(C.SCR_BATTLE_RESULT)||
               sm.isScreenOpened(C.SCR_BATTLE_OPTIONS)){
                status="modal or missing screen";if(t.tries>=3){stop();return;}
            }else{
                // Prevent a late timeline frame from opening the interface
                // again after the user has selected an action.
                if(top.mcFinishMove)top.mcFinishMove.gotoAndStop(1);
                b.showFinishMovesInterface();
                status="restored";trace("Local campaign FINISH UI restored");
                if(ready(bottom)||t.tries>=3){stop();return;}
            }
        }catch(e:Error){status="check error "+e.message;trace("Campaign finish UI",e.message);if(t.tries>=3){stop();return;}}
        if(t===pending)timer=setTimeout(function():void{check(t);},3000);
    }
}
}
