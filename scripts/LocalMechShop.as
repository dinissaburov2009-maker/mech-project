package {
import flash.utils.Dictionary;
import flash.utils.getDefinitionByName;

// Native preview of the nine owner-observed cards. IDs in the 90000 range
// are private local identifiers, not recovered server pack IDs. Item artwork
// and rarity were matched to the actual catalog; display level is unknown.
public class LocalMechShop {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const OFFERS:Array=__OBSERVED_MECH_SHOP__;
    private static const LOCAL_ID:int=90000;
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object{return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function guest(dm:Object):Boolean{return dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.myProfile&&dm.guestSharedObject&&(dm.gameType==1||dm.gameType==2);}
    private static function observed(id:int):Object{return id>LOCAL_ID&&id<=LOCAL_ID+OFFERS.length?OFFERS[id-LOCAL_ID-1]:null;}
    public static function prepare():void {
        var dm:Object=data();if(!guest(dm))return;
        // Never replace original server-supplied records or another module's catalog.
        if(dm.mechShopData)for each(var existing:Object in dm.mechShopData)if(existing)return;
        if(!dm.itemsDB)return;
        var M:Class=getDefinitionByName(PKG+"shop.BMMechShopData") as Class;
        var P:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMStarterPackData") as Class;
        var packs:Dictionary=dm.starterPackData||new Dictionary(),shop:Object={},staged:Object={};
        for(var i:int=0;i<OFFERS.length;i++){
            var offer:Object=OFFERS[i],id:int=LOCAL_ID+i+1;
            if(packs[id])return;
            var row:Object=new P();row.packID=id;row.starterPackShopID=id;row.priceType=2;row.price=String(offer.price_tokens);
            // Approximate yellow/red/blue tint of source previews, not a proven server color ID.
            row.mechColorID=i<3?6:i<6?209:101;
            for each(var card:Object in offer.cards){
                // Ambiguous torso uses the visually identical sprite solely for preview.
                var item:int=int(card.level1_candidates[0].id),r:Object=dm.itemsDB[item];
                if(!r||r.isDeprecated||r.specialStatus!=card.visible_rarity||r.damageType!=card.visible_element||r.displayLevel!=1||r.grp!=card.graphic)return;
                row[card.slot_inferred]=item;
            }
            staged[id]=row;
            var key:String="mechShop_"+(i<3?"phys":i<6?"heat":"energy")+"Mech"+(i%3+1);
            shop[id]=new M(id,id,offer.price_tokens,0,offer.name,key,true);
        }
        for(var k:String in staged)packs[int(k)]=staged[k];
        dm.starterPackData=packs;dm.mechShopData=shop;
    }
    public static function annotate(item:Object):void {
        if(!guest(data())||!item||!observed(int(item.id)))return;
        if(String(item.infoOnlyText2).indexOf("Local preview")<0)item.infoOnlyText2+="<BR>Local preview: item levels not captured.";
    }
    public static function unavailable(item:Object):Boolean {
        if(!guest(data())||!item||!observed(int(item.id)))return false;
        screens().screenConfirmation.displayCustomMessage("Original item levels / purchase data not verified yet. No tokens spent.");return true;
    }
}
}
