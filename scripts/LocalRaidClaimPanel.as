// Explicit, disabled-by-default native weekly claim route. No synthesized
// weekly state: a valid existing frozen local ledger is required.
package {
import flash.utils.getDefinitionByName;
public class LocalRaidClaimPanel {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var expected:Object;
    private static var processing:Boolean=false;
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object{return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    private static function idle(dm:Object,sm:Object):Boolean {
        return dm&&sm&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&
            !LocalArenaMatch.active&&!sm.isBattleOpened()&&LocalRaidMapSession.selectorIdle(dm)&&
            sm.isScreenOpened("screenRaidMenu")&&!sm.isScreenOpened("screenConfirmation")&&
            !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    public static function openPending(menu:Object):void {
        var dm:Object=data(),sm:Object=screens();expected=null;
        if(!idle(dm,sm)||sm.screenRaidMenu!==menu||!dm.guestSharedObject.data.hasOwnProperty("mechLocalRaidSettlementV1"))return;
        try {
            var p:Object=LocalRaidDurableWallet.pending(dm.guestSharedObject);
            if(!p||p.policy!=="raid-local-merit-v1")return;
            var C:Class=getDefinitionByName("net.battleMechsMulti.data.BMRewardData") as Class;
            var reward:Object=new C({gold:p.gold,tokens:p.tokens});
            dm.raidData.lastRaidReward=reward;dm.raidData.lastRaidRank=p.rank;dm.raidData.lastRaidLevel=p.tier;
            expected={dm:dm,key:p.key,reward:reward,rank:p.rank};
            sm.addScreen("screenRaidClaimReward");
        }catch(e:Error){expected=null;dm.raidData.lastRaidReward=null;trace("Local Raid final prize unavailable: "+e.message);}
    }
    public static function decorate(screen:Object):void {
        if(!expected||expected.dm!==data()||expected.reward!==data().raidData.lastRaidReward){
            screen.btnClaim.disableMe();return;
        }
        screen.txtTitle.text="LOCAL RAID FINISHED";
        screen.txtRank.text="Local placement #"+expected.rank;
    }
    public static function claim(screen:Object):void {
        if(processing)return;
        var dm:Object=data(),sm:Object=screens();
        if(!expected||expected.dm!==dm||expected.reward!==dm.raidData.lastRaidReward||
            !idle(dm,sm)||sm.screenRaidClaimReward!==screen||!sm.isScreenOpened("screenRaidClaimReward"))return;
        var reward:Object=expected.reward,tx:Object=null;processing=true;
        screen.btnClaim.disableMe();
        try {
            tx=LocalRaidDurableWallet.claim(dm.guestSharedObject,dm.myProfile,expected.key);
            need(tx!==null,"Raid prize changed; reopen menu");
            // Do not call native raid_claimReward. After one durable commit,
            // use the stock animation with exact-object prepaid interception.
            expected=null;dm.raidData.rewardClaimed();
            LocalRaidPrepaidRewards.arm(reward,tx);
            sm.removeScreen("screenRaidClaimReward");
            dm.giveRewardPopup(reward);
        }catch(e:Error){
            // A failed/uncertain flush is quarantined by the wallet bridge.
            // No repeat grant from this screen. A committed prize is already
            // in the wallet even if its presentation fails.
            expected=null;dm.raidData.rewardClaimed();
            if(sm.isScreenOpened("screenRaidClaimReward"))sm.removeScreen("screenRaidClaimReward");
            sm.screenConfirmation.displayCustomMessage(tx?"Raid prize saved; reopen the menu to refresh.":"Raid prize unavailable; restart to reconcile your save.");
        }finally {LocalRaidPrepaidRewards.clear(reward);processing=false;}
    }
}
}
