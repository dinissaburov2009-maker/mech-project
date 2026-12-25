package {
import flash.utils.Dictionary;
import flash.utils.getDefinitionByName;

// Captured premiumPackages rows; no external purchase, advertisement or RNG.
public class LocalPremiumShop {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const OFFERS:Array=__PREMIUM_PACKAGES__;
    private static const consumed:Dictionary=new Dictionary(true);
    private static var busy:Boolean;
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object{return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function shop():Object{return Object(getDefinitionByName(PKG+"shop.BMShopManager")).gi();}
    private static function guest(dm:Object):Boolean{return dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.myProfile&&dm.guestSharedObject&&(dm.gameType==1||dm.gameType==2);}
    private static function notice(s:String):void{try{screens().screenConfirmation.displayCustomMessage(s);}catch(e:Error){trace("LocalPremiumShop",s,e.message);}}
    private static function language(key:String):String{return Object(getDefinitionByName(PKG+"BMLanguageManager")).getInstance().getText(key);}
    public static function prepare():void {
        var dm:Object=data();if(!guest(dm)||!dm.premiumPackages)return;
        // The native showPremium hook creates Vector.<BMPremiumPackageData>.
        var C:Class=getDefinitionByName(PKG+"shop.BMPremiumPackageData") as Class;
        for each(var offer:Object in OFFERS){var r:Object=new C();r.parse(offer);dm.premiumPackages.push(r);}
    }
    public static function insufficient(required:int):void {
        notice(language("confirmation_notEnoughTokens_noValue"));
    }
    private static function find(id:int):Object {for each(var row:Object in OFFERS)if(row.premiumPackageID==id)return row;return null;}
    // Native loader already reads these exact two fields. Change only them in
    // the existing serialized profile, not all unrelated state or queues.
    private static function commit(dm:Object,cost:uint,hours:uint):void {
        var p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data,raw:Object=root.profile;
        dm.updateCurrentTime();
        var now:Number=Math.ceil(dm.currentTime),oldTime:Number=dm.premiumAccountTime,oldTokens:Number=p.tokens;
        var oldBonus:Number=p.tokens_bonus,oldSupport:Number=p.tokens_supporter;
        if(!raw||!isFinite(now)||now<=0||!isFinite(oldTime)||oldTime<0||oldTokens<cost||
           raw.tokens!==oldTokens||Number(raw.premiumAccountTime)!=oldTime)throw Error("Premium purchase requires a synchronized local save.");
        // The original client accepts an absolute new expiry from the server.
        // Offline extension is conservative additive time, never removes paid time.
        var until:Number=Math.max(now,oldTime)+hours*3600;
        if(until>4294967295)throw Error("Premium duration limit reached.");
        var oldRawTime:*=raw.premiumAccountTime,oldRawTokens:*=raw.tokens;
        try {
            p.removeFromTokens(cost);dm.premiumAccountTime=until;
            if(p.tokens!=oldTokens-cost||dm.premiumAccountTime!=until)throw Error("Premium currency update failed.");
            raw.tokens=p.tokens;raw.premiumAccountTime=until;
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Premium purchase storage unavailable.");
        }catch(e:Error){
            p.tokens=oldTokens;p.tokens_bonus=oldBonus;p.tokens_supporter=oldSupport;dm.premiumAccountTime=oldTime;
            raw.tokens=oldRawTokens;raw.premiumAccountTime=oldRawTime;
            try{dm.guestSharedObject.flush();}catch(rollback:Error){trace("Premium rollback",rollback.message);}
            throw e;
        }
    }
    public static function buy(item:Object,qty:int):void {
        if(busy)return;
        var dm:Object=data(),sm:Object=screens(),manager:Object=shop(),info:Object=sm.screenShopItemInfo;
        if(!guest(dm)||!info||!sm.isScreenOpened("screenShopItemInfo")||!info.parent||consumed[info])return;
        busy=true;
        try {
            var offer:Object=find(int(item.id)),r:Object=dm.getPremiumPackage(int(item.id));
            if(!offer||!r||manager.currentCategory!=manager.category_premium||item.category!=manager.category_premium||
               item.currency!=1||qty!=1||r.id!=offer.premiumPackageID||r.tokens!=offer.tokens||r.durationHours!=offer.durationHours||
               Number(String(item.price).split(",").join(""))!=offer.tokens||Number(item.discount)>0)throw Error("Premium package or sale unavailable offline.");
            if(dm.myProfile.tokens<offer.tokens){insufficient(offer.tokens);return;}
            commit(dm,uint(offer.tokens),uint(offer.durationHours));consumed[info]=true;
            // Native premiumBought would charge again. Publish its successful
            // local notification only after persistence, preserving timer/UI.
            try{
                if(manager.isScreenOpened())sm.screenGlobalShop.refreshGoldTokensTexts();
                sm.screenConfirmation.displayCustomMessage(language("globalShop_premiumAccountBought"));
                var pub:Object=Object(getDefinitionByName("net.battleMechsMulti.utils.BMPubSub"));
                pub.pub(pub.MESSAGE_PREMIUM_PACKAGE_BOUGHT,dm.premiumAccountTime);
            }catch(ui:Error){trace("Premium paid, UI notification",ui.message);}
        }catch(e:Error){notice(e.message);}
        finally{busy=false;}
    }
    // Called exactly once at fresh ordinary local campaign creation, before
    // native persistence; the native map calculates matching hpMax itself.
    public static function boostFreshStats(row:Object):void {
        var dm:Object=data();
        if(!guest(dm)||!row||dm.raidData.isRaidInProgress()||!dm.isPremiumAccountActive()||
           Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())return;
        if(row.hp>0&&row.hp==row.hpMax&&!row.missionOriginValuesCreated){row.hp=Math.ceil(row.hp*1.2);row.hpMax=row.hp;}
    }
}
}
