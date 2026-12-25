package {
import flash.utils.getDefinitionByName;
// Native storefront reference, current owner-observed regional price labels.
// No payment, video, token grant or external request is ever initiated here.
public class LocalTokenReferenceShop {
    private static const PKG:String="net.battleMechsMulti.";
    private static const OFFERS:Array=[
        ["4","25 x 30 days","149 RUB",0,"30 DAY PASS"],
        ["997","","COME LATER",0,""],
        ["3","530","299 RUB",0,""],
        ["1","50","25 RUB",0,""],
        ["2","250","149 RUB",0,""],
        ["4","1,100","790 RUB",0,""],
        ["5","2,900","1290 RUB",1,""],
        ["6","6,500","2599 RUB",2,""]
    ];
    public static function show(view:Object):void {
        var manager:Object=Object(getDefinitionByName(PKG+"managers.shop.BMShopManager")).gi();
        var dm:Object=Object(getDefinitionByName(PKG+"managers.BMDataManager")).getInstance();
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.guestSharedObject)return;
        var C:Class=getDefinitionByName(PKG+"screens.shop.BMShopItemViewData") as Class;
        var cards:Array=[];
        for(var i:int=0;i<OFFERS.length;i++){
            var row:Array=OFFERS[i],card:Object=new C();
            card.id=i;card.currency=2;card.imagePath="general";card.imageName="globalShop_tokens"+row[0];
            card.bodyText=row[1];card.price=row[2];card.specialBanner=row[3];
            card.titleTop=i==0?"30 DAY PASS • OFFLINE":"OFFLINE";
            if(i==0)card.bodyTextSize=27;
            if(i==1){card.timerEnd=dm.currentTime;card.timerCompleteText="COME LATER";}
            cards.push(card);
        }
        view.setItems(cards,manager.currentCategory!=manager.category_tokens);
        view.onSelect=refuse;
        view.selectCategoryTab(manager.category_tokens);
    }
    private static function refuse(card:Object):void {
        var sm:Object=Object(getDefinitionByName(PKG+"managers.BMScreensManager")).getInstance();
        sm.screenConfirmation.displayCustomMessage("Offline reference only. Real-money purchases and reward ads are not available. No payment or tokens were processed.");
    }
}
}
