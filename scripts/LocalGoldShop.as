package {
import flash.utils.Dictionary;
import flash.utils.getDefinitionByName;

// The four token-for-gold offers observed in the original captured initial data.
// No real payment, sale simulation, server call or additional reward is made.
public class LocalGoldShop {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const OFFERS:Object={1:{cost:50,gold:50000},2:{cost:200,gold:230000},
        3:{cost:500,gold:650000},4:{cost:1000,gold:1550000}};
    private static const consumed:Dictionary=new Dictionary(true);
    private static var busy:Boolean;
    public static var status:String="gold shop idle";
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function shop():Object {return Object(getDefinitionByName(PKG+"shop.BMShopManager")).gi();}
    private static function guest(dm:Object):Boolean {
        return dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.myProfile!=null && dm.guestSharedObject!=null;
    }
    private static function matching(row:Object,id:int,offer:Object):Boolean {
        return row!=null && offer!=null && row.goldPackageID==id && row.costTokens==offer.cost && row.gold==offer.gold;
    }
    public static function prepare():void {
        var dm:Object=data();
        if(!guest(dm))return;
        // Offline initialization deliberately skips settingsAndProfile,
        // which ordinarily fills this DB while loading the online profile.
        // Recreate only the exact captured native records, without touching
        // profile, tokens, sale state, or other server-dependent fields.
        var C:Class=getDefinitionByName(PKG+"shop.BMGoldPackageData") as Class;
        var rows:Array=[];
        for(var key:String in OFFERS) {
            var id:int=int(key),offer:Object=OFFERS[key];
            var title:String=["","50,000","230,000","650,000","1,550,000"][id];
            var banner:int=[0,0,0,1,2][id];
            // Missing costTokensDefault means zero, including affected AIR.
            rows[id]=new C(title,"",id,offer.cost,0,offer.gold,id,banner,id);
        }
        dm.goldPackagesDB=rows;
    }
    private static function notice(message:String):void {
        status=message;
        try {screens().screenConfirmation.displayCustomMessage(message);} catch(e:Error) {trace("LocalGoldShop: "+message+" "+e.message);}
    }
    public static function insufficient(required:int):void {
        notice("Not enough tokens for this gold package.");
    }
    // Called only inside the local native buyGold callback. Save and verify
    // both currencies before reporting success; rollback the native token
    // buckets as well on any persistence failure.
    private static function commit(dm:Object,cost:int,gold:int):void {
        var p:Object=dm.myProfile;
        var old:Object={gold:p.gold,tokens:p.tokens,bonus:p.tokens_bonus,support:p.tokens_supporter};
        if(cost<=0 || gold<=0 || old.tokens<cost || old.gold<0 ||
           Number(old.gold)+gold>2147483647)throw Error("Gold purchase unavailable: insufficient tokens or gold limit.");
        try {
            p.gold=Number(old.gold)+gold;
            p.removeFromTokens(cost);
            if(p.gold!=Number(old.gold)+gold || p.tokens!=old.tokens-cost)throw Error("Currency update failed.");
            dm.saveGuestData("local gold purchase");
            if(dm.guestSharedObject.flush()!="flushed" ||
               dm.guestSharedObject.data.profile.gold!=p.gold ||
               dm.guestSharedObject.data.profile.tokens!=p.tokens)throw Error("Gold purchase storage unavailable.");
        } catch(failure:Error) {
            p.gold=old.gold; p.tokens=old.tokens; p.tokens_bonus=old.bonus; p.tokens_supporter=old.support;
            try {
                dm.saveGuestData("local gold rollback");
                if(dm.guestSharedObject.flush()!="flushed")trace("LocalGoldShop rollback flush unavailable");
            } catch(rollback:Error) {trace("LocalGoldShop rollback: "+rollback.message);}
            throw failure;
        }
    }
    public static function buy(item:Object,qty:int):void {
        if(busy)return;
        var dm:Object=data(),sm:Object=screens(),manager:Object=shop(),info:Object=sm.screenShopItemInfo;
        if(!guest(dm)||info==null||!sm.isScreenOpened("screenShopItemInfo")||info.parent==null||consumed[info])return;
        busy=true;
        try {
            var id:int=int(item.id),offer:Object=OFFERS[id];
            if(manager.currentCategory!=manager.category_gold||item.category!=manager.category_gold||
               item.currency!=1||qty!=1||!matching(dm.goldPackagesDB[id],id,offer)||
               Number(String(item.price).split(",").join(""))!=offer.cost)throw Error("Gold package is unavailable.");
            if(dm.myProfile.tokens<offer.cost){insufficient(offer.cost);return;}
            commit(dm,offer.cost,offer.gold);
            consumed[info]=true;
            status="gold bought "+id;
            // Do not call native goldBought(): it applies the charge AGAIN.
            // Reuse only its original successful confirmation and refresh.
            try {
                sm.screenConfirmation.displayQuestionOrNotification("goldBought",offer.gold,offer.cost);
                sm.screenGlobalShop.refreshGoldTokensTexts();
            } catch(ui:Error) {trace("LocalGoldShop completed; confirmation: "+ui.message);}
        } catch(e:Error) {notice(e.message);}
        finally {busy=false;}
    }
}
}
