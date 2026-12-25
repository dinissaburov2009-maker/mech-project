package {
import flash.utils.Dictionary;
import flash.utils.getDefinitionByName;

// Native local catalog of the nine owner-observed cards. IDs in the 90000 range
// are private local identifiers, not recovered server pack IDs. Item artwork
// and rarity were matched to the actual catalog; other levels remain inferred L1.
public class LocalMechShop {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const OFFERS:Array=__OBSERVED_MECH_SHOP__;
    private static const LOCAL_ID:int=90000;
    private static var busy:Boolean=false;
    private static const STATE:String="mechLocalShopState";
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
            row.mechColorID=i<3?6:i<6?8:3;
            for each(var card:Object in offer.cards){
                // Exact Metal Booster L1 confirmed; remaining 128 visual families use L1 assumption.
                var item:int=int(card.level1_candidates[0].id),r:Object=dm.itemsDB[item];
                if(!r||r.isDeprecated||r.specialStatus!=card.visible_rarity||r.damageType!=card.visible_element||r.displayLevel!=1||r.grp!=card.graphic)return;
                row[card.slot_inferred]=item;
            }
            staged[id]=row;
            var key:String="mechShop_"+(i<3?"phys":i<6?"heat":"energy")+"Mech"+(i%3+1);
            shop[id]=new M(id,id,offer.price_tokens,0,offer.name,key,true);
        }
        for(var k:String in staged)packs[int(k)]=staged[k];
        dm.starterPackData=packs;dm.mechShopData=shop;restore(dm);
    }
    private static function notice(msg:String):void {try{screens().screenConfirmation.displayCustomMessage(msg);}catch(e:Error){trace("LocalMechShop",msg,e.message);}}
    private static function state(dm:Object):Object {
        var root:Object=dm.guestSharedObject.data,s:Object=root[STATE];
        if(!s)return {version:1,bought:{},pending:0};
        if(s.version!=1||!s.bought||int(s.pending)!=s.pending||(s.pending&&!observed(int(s.pending))))throw Error("Invalid saved local mech purchase");
        for(var k:String in s.bought)if(!observed(int(k))||s.bought[k]!==true)throw Error("Invalid saved mech purchase flag");
        if(s.pending&&!s.bought[String(s.pending)])throw Error("Pending purchase identity missing");
        return s;
    }
    private static function copyState(s:Object):Object {
        var bought:Object={};for(var key:String in s.bought)bought[key]=s.bought[key];
        return {version:1,bought:bought,pending:s.pending};
    }
    public static function restore(dm:Object):void {
        if(!guest(dm))return;
        try{
            var s:Object=state(dm),p:Object=dm.myProfile;
            if(p.pendingStarterPackMech&&!observed(int(p.pendingStarterPackMech)))return;
            p.pendingStarterPackMech=s.pending;
            for(var key:String in s.bought)p.shopMechsBought[key]=1;
        }catch(e:Error){trace("Local mech shop restore",e.message);}
    }
    private static function idle(dm:Object):Boolean {
        var p:Object=dm.myProfile,raw:Object=dm.guestSharedObject.data.profile;
        return !LocalArenaMatch.active&&!screens().isBattleOpened()&&!(p.missionID>0&&p.mission_layout)&&
            !(raw&&raw.missionID>0&&raw.mission_layout)&&!dm.raidData.isRaidInProgress();
    }
    private static function sameItems(dm:Object):Boolean {
        var a:Array=dm.guestSharedObject.data.items as Array,b:Array=dm.myPlayerData.items;
        if(!a||!b||a.length!=b.length)return false;
        // Native guest load reconstructs playerItemID sequentially from the
        // saved row order (including after a user consumed/removed items).
        // Accept this one exact reindex only when every ordered semantic row
        // matches. Any other identity or content discrepancy fails closed.
        var exact:Boolean=true,nativeReindex:Boolean=true,rawIDs:Object={},liveIDs:Object={};
        for(var i:int=0;i<a.length;i++){
            if(!a[i]||!b[i])return false;
            for each(var k:String in ["itemID","equipmentType","equipmentID","equipped","colorID","power","weight"])
                if(a[i][k]!=b[i][k])return false;
            var rawID:Number=Number(a[i].playerItemID),liveID:Number=Number(b[i].playerItemID);
            if(!isFinite(rawID)||rawID<=0||rawID>4294967295||Math.floor(rawID)!=rawID||rawIDs[String(rawID)]||
               !isFinite(liveID)||liveID<=0||liveID>4294967295||Math.floor(liveID)!=liveID||liveIDs[String(liveID)])return false;
            rawIDs[String(rawID)]=true;liveIDs[String(liveID)]=true;
            if(rawID!=liveID)exact=false;
            if(liveID!=i+1)nativeReindex=false;
        }
        return exact||nativeReindex;
    }
    public static function annotate(item:Object):void {
        if(!guest(data())||!item||!observed(int(item.id)))return;
        // Preserve original compact title and description; the buy confirmation
        // explicitly discloses inferred levels before any token deduction.
    }
    public static function buy(item:Object):void {
        var dm:Object=data(),id:int=item?int(item.id):0,offer:Object=observed(id);
        if(busy||!guest(dm)||!offer)return;
        try{
            var manager:Object=Object(getDefinitionByName(PKG+"shop.BMShopManager")).gi();
            if(manager.currentCategory!=manager.category_mechs||item.currency!=1||Number(String(item.price).split(",").join(""))!=offer.price_tokens)throw Error("Mech offer unavailable");
            var s:Object=state(dm);
            if(!idle(dm))throw Error("Finish or abort your current battle first.");
            if(s.bought[String(id)])throw Error("Already bought.");
            if(s.pending||dm.myProfile.pendingStarterPackMech)throw Error("Redeem your pending mech first.");
            if(dm.myProfile.tokens<offer.price_tokens)throw Error("Not enough tokens.");
            busy=true;
            screens().screenConfirmation.displayCustomYesNoQuestion("Buy "+offer.name+" for "+offer.price_tokens+" tokens? Original item families and rarity matched; local item levels are 1 (mostly inferred).",function(yes:Boolean):void {
                try{if(yes)commitPurchase(id);}catch(e:Error){notice(e.message);}finally{busy=false;}
            });
        }catch(e:Error){busy=false;notice(e.message);}
    }
    private static function commitPurchase(id:int):void {
        var dm:Object=data(),p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data,raw:Object=root.profile,offer:Object=observed(id),s:Object=state(dm);
        if(!guest(dm)||!idle(dm)||!offer||s.pending||p.pendingStarterPackMech||s.bought[String(id)]||p.tokens<offer.price_tokens||!raw||raw.tokens!=p.tokens)throw Error("Mech purchase no longer available.");
        var before:*=root[STATE],next:Object=copyState(s),oldTokens:Number=p.tokens,bonus:Number=p.tokens_bonus,support:Number=p.tokens_supporter,rawTokens:*=raw.tokens;
        next.pending=id;next.bought[String(id)]=true;
        try{
            p.removeFromTokens(uint(offer.price_tokens));if(p.tokens!=oldTokens-offer.price_tokens)throw Error("Token update failed.");
            raw.tokens=p.tokens;root[STATE]=next;
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Mech purchase storage unavailable.");
        }catch(e:Error){p.tokens=oldTokens;p.tokens_bonus=bonus;p.tokens_supporter=support;raw.tokens=rawTokens;if(before===undefined)delete root[STATE];else root[STATE]=before;try{dm.guestSharedObject.flush();}catch(rollback:Error){}throw e;}
        restore(dm);refresh(dm);
        // Match the native route: automatically redeem into a free unlocked
        // slot; otherwise retain paid pending pack for manual Workshop redeem.
        try {
            for(var slot:int=1;slot<=Math.min(3,unlocked(dm));slot++){
                if(!dm.myPlayerData.mechStructures[slot])continue;
                var occupied:Boolean=false;
                for each(var part:Object in dm.myPlayerData.items)if(part.equipped==slot){occupied=true;break;}
                if(!occupied){redeem(dm,slot);notice("Mech bought and equipped in slot "+slot+".");return;}
            }
        }catch(redeemError:Error){trace("Local pending mech auto redeem",redeemError.message);}
        // If automatic placement is unavailable the paid pack is already
        // durable. Never display a failed-purchase error after taking tokens.
        notice("Mech bought. Redeem it in Workshop.");
    }
    private static function unlocked(dm:Object):int {
        try{return Math.min(3,int(Object(getDefinitionByName("net.battleMechsMulti.mobiles.unlockedMechSlotsResolver.BMUnlockedMechSlotsResolver")).getNumberOfMechsUnlocked()));}
        catch(e:Error){
            // Native resolver can access an absent online mech-build manager
            // when the guest has high-level extra slots. Preserve the native
            // level unlock count, limited to the three supported mech slots.
            try{return Math.min(3,int(dm.getNumberOfMechsUnlocked()));}catch(fallback:Error){return 1;}
        }
        return 1;
    }
    public static function manual(screen:Object,slot:int):void {
        if(busy)return;
        var dm:Object=data();if(!guest(dm))return;
        try{
            var s:Object=state(dm),offer:Object=observed(int(s.pending));if(!offer)throw Error("No local mech to redeem.");
            if(!idle(dm)||slot<1||slot>unlocked(dm))throw Error("Mech slot unavailable.");
            busy=true;
            screens().screenConfirmation.displayCustomYesNoQuestion("Redeem "+offer.name+" into this slot? Existing equipment stays in your inventory.",function(yes:Boolean):void{
                try{if(yes){redeem(dm,slot);notice("Mech redeemed.");}}
                catch(e:Error){notice(e.message);}finally{busy=false;}
            });
        }catch(e:Error){busy=false;notice(e.message);}
    }
    private static function redeem(dm:Object,slot:int):void {
        var p:Object=dm.myProfile,holder:Object=dm.myPlayerData,root:Object=dm.guestSharedObject.data,s:Object=state(dm),offer:Object=observed(int(s.pending));
        if(!idle(dm)||!offer||p.pendingStarterPackMech!=s.pending||slot<1||slot>unlocked(dm)||!holder.mechStructures[slot]||!sameItems(dm))throw Error("Mech redemption unavailable.");
        var limit:Object=p.inventorySizeState;
        if(limit&&limit.maxSize>0&&!limit.isInGracePeriod()&&dm.getNumOfInventoryItemsForInventorySize()+offer.cards.length>limit.maxSize)throw Error("Inventory full.");
        var oldItems:Array=root.items,previous:*=root[STATE],next:Object=copyState(s),len:int=holder.items.length,counter:uint=holder.playerItemIDCounter,oldNew:int=p.newItemsPurchased.length;
        var moved:Array=[];next.pending=0;
        for each(var card:Object in offer.cards){var item:Object=dm.itemsDB[int(card.level1_candidates[0].id)];if(!item||item.isDeprecated||item.specialStatus!=card.visible_rarity||item.displayLevel!=1)throw Error("Verified preview item unavailable.");}
        try {
            for each(var old:Object in holder.items)if(old.equipped==slot){moved.push({row:old,equipped:old.equipped,equipmentID:old.equipmentID});old.resetEquippedData();}
            var color:int=int((int(s.pending)-LOCAL_ID-1)/3)==0?6:int((int(s.pending)-LOCAL_ID-1)/3)==1?8:3;
            for each(card in offer.cards){
                var idx:int=int(String(card.slot_inferred).match(/\d+$/)?String(card.slot_inferred).match(/\d+$/)[0]:0);
                dm.addPlayerItemDataToInventory(dm.player1PlayerID,int(card.level1_candidates[0].id),0,idx,slot,0,color);
            }
            if(holder.items.length!=len+offer.cards.length)throw Error("Incomplete local item grant.");
            dm.updateMechStructure(dm.player1PlayerID,slot);holder.updateMechsWeight();
            root.items=holder.items.concat();root[STATE]=next;
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Mech redemption storage unavailable.");
        }catch(e:Error){
            holder.items.length=len;holder.playerItemIDCounter=counter;holder.updateExistingPlayerItemIDs();p.newItemsPurchased.length=oldNew;
            for each(var m:Object in moved){m.row.equipped=m.equipped;m.row.equipmentID=m.equipmentID;}
            root.items=oldItems;root[STATE]=previous;dm.updateMechStructure(dm.player1PlayerID,slot);holder.updateMechsWeight();try{dm.guestSharedObject.flush();}catch(rollback:Error){}throw e;
        }
        restore(dm);refresh(dm);
        if(screens().isScreenOpened("screenWorkshop"))screens().screenWorkshop.onRedeemMechComplete(true);
    }
    private static function refresh(dm:Object):void {
        try{var sm:Object=screens();if(sm.isScreenOpened("screenMainMenu"))sm.screenMainMenu.refreshStarterPackMechCounter();
            if(sm.isScreenOpened("screenGlobalShop")){sm.screenGlobalShop.refreshGoldTokensTexts();Object(getDefinitionByName(PKG+"shop.BMShopManager")).gi().showMechs();}}
        catch(e:Error){trace("Local mech shop refresh",e.message);}
    }
}
}
