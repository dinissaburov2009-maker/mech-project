package {
import flash.utils.Dictionary;
import flash.utils.getDefinitionByName;

// Offline pricing is a provisional local balance, NOT recovered server data.
// Public player reports support five slots per expansion and escalating cost;
// the starting cost and maximum capacity are not established in the original.
public class LocalInventoryExpansion {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const FIRST:int=__INVENTORY_FIRST_COST__;
    private static const STEP:int=5;
    private static const SLOTS:int=5;
    // Local post-tutorial design baseline, not a recovered original table.
    // Native tutorial L2/L3 cap10 remains untouched; setTutorialLevel(14)
    // first writes completed state (114), then its ordinary save calls
    // remember() here. Restore applies the identical lower bound on reload.
    private static const POST_TUTORIAL_BASE:int=100;
    private static const LIMIT:int=__INVENTORY_LOCAL_LIMIT__;
    private static const KEY:String="mechLocalInventoryExpansion";
    private static var busy:Boolean=false;
    private static var consumed:Dictionary=new Dictionary(true);
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object{return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function local(dm:Object):Boolean{return dm&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.myProfile&&dm.myProfile.inventorySizeState&&dm.guestSharedObject&&(dm.gameType==1||dm.gameType==2);}
    private static function tutorial():Boolean{return Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();}
    private static function whole(v:*):Boolean{return v is Number&&isFinite(Number(v))&&Number(v)>=0&&Number(v)<=2147483647&&Math.floor(Number(v))==Number(v);}
    private static function state(dm:Object):Object {
        var saved:*=dm.guestSharedObject.data[KEY],current:int=dm.myProfile.inventorySizeState.maxSize;
        if(saved===undefined)return {version:1,count:0,cap:Math.max(POST_TUTORIAL_BASE,current)};
        if(!saved||saved.version!=1||!whole(saved.count)||saved.count>Math.ceil(LIMIT/SLOTS)||
           !whole(saved.cap)||saved.cap<1||saved.cap<saved.count*SLOTS)throw Error("Invalid saved inventory expansion");
        // Existing paid count and absolute capacity are durable. A local
        // baseline floor is not another purchase: never add count*SLOTS to
        // an already paid absolute cap or infer missing purchases.
        return {version:1,count:int(saved.count),cap:Math.max(POST_TUTORIAL_BASE,current,int(saved.cap))};
    }
    private static function price(count:int):int{return FIRST+STEP*count;}
    private static function apply(dm:Object,s:Object):void {
        var limit:Object=dm.myProfile.inventorySizeState;
        limit.maxSize=s.cap;
        // Never shrink migrated capacity, and never permit free partial buys.
        var possible:Boolean=s.cap<=LIMIT-SLOTS;
        limit.expansionSlotsIncrease=possible?SLOTS:0;
        limit.expansionTokensCost=possible?price(s.count):0;
    }
    public static function restore(dm:Object):void {
        if(!local(dm)||tutorial())return;
        try{apply(dm,state(dm));}
        catch(e:Error){trace("Local inventory restore",e.message);dm.myProfile.inventorySizeState.expansionSlotsIncrease=0;dm.myProfile.inventorySizeState.expansionTokensCost=0;}
    }
    // Native levelUp payload is an absolute size (not a delta). Preserve the
    // durable lower bound and accept any larger current absolute size; do not
    // guess hidden level-granted increments or count paid slots twice.
    public static function remember(dm:Object):void {
        if(!local(dm)||tutorial())return;
        try{var s:Object=state(dm);apply(dm,s);dm.guestSharedObject.data[KEY]=s;}
        catch(e:Error){trace("Local inventory save",e.message);}
    }
    public static function prepare(dialog:Object):void {restore(data());}
    public static function levelUp(manager:Object,ignored:Object):void {restore(data());}
    private static function opened(sm:Object,dialog:Object):Boolean {
        return dialog&&dialog.parent!=null&&((sm.screenInventoryExpand===dialog&&sm.isScreenOpened("screenInventoryExpand"))||
            (sm.screenInventoryFull===dialog&&sm.isScreenOpened("screenInventoryFull")));
    }
    public static function direct(dm:Object):void {
        if(!local(dm))return;
        var sm:Object=screens();
        if(sm.isScreenOpened("screenInventoryExpand"))buy(sm.screenInventoryExpand);
        else if(sm.isScreenOpened("screenInventoryFull"))buy(sm.screenInventoryFull);
    }
    private static function notice(sm:Object,msg:String):void {try{sm.screenConfirmation.displayCustomMessage(msg);}catch(e:Error){trace("Local inventory",msg,e.message);}}
    public static function buy(dialog:Object):void {
        var dm:Object=data(),sm:Object=screens();
        if(busy||!local(dm)||tutorial()||!opened(sm,dialog)||consumed[dialog])return;
        busy=true;consumed[dialog]=true;
        try {
            // Validate the quote already displayed in both native dialogs;
            // close it only once so repeated/stale click events cannot charge.
            var p:Object=dm.myProfile,s:Object=state(dm),lim:Object=p.inventorySizeState;
            var cost:int=price(s.count),root:Object=dm.guestSharedObject.data;
            dialog.backClicked();
            if(s.cap>LIMIT-SLOTS){notice(sm,"Inventory expansion limit reached.");return;}
            if(lim.maxSize!=s.cap||lim.expansionTokensCost!=cost||lim.expansionSlotsIncrease!=SLOTS)throw Error("Inventory offer changed. Please reopen it.");
            if(p.tokens<cost){sm.screenConfirmation.displayQuestionOrNotification("notEnoughTokens_noValue");return;}
            if(cost<=0||!whole(p.tokens))throw Error("Invalid token balance");
            var prior:*=root[KEY],old:Object={tokens:p.tokens,bonus:p.tokens_bonus,support:p.tokens_supporter,
                cap:lim.maxSize,cost:lim.expansionTokensCost,slots:lim.expansionSlotsIncrease,gold:p.gold};
            var next:Object={version:1,count:s.count+1,cap:s.cap+SLOTS};
            try {
                p.removeFromTokens(cost);apply(dm,next);root[KEY]=next;
                if(p.tokens!=old.tokens-cost||p.gold!=old.gold)throw Error("Inventory transaction mismatch");
                dm.saveGuestData("local inventory expansion");
                if(dm.guestSharedObject.flush()!="flushed"||root.profile.tokens!=p.tokens||root.profile.gold!=old.gold||
                    root[KEY].count!=next.count||root[KEY].cap!=next.cap)throw Error("Inventory expansion storage unavailable.");
            }catch(failure:Error){
                p.tokens=old.tokens;p.tokens_bonus=old.bonus;p.tokens_supporter=old.support;p.gold=old.gold;
                lim.maxSize=old.cap;lim.expansionTokensCost=old.cost;lim.expansionSlotsIncrease=old.slots;
                if(prior===undefined)delete root[KEY];else root[KEY]=prior;
                try{dm.saveGuestData("local inventory expansion rollback");if(dm.guestSharedObject.flush()!="flushed")trace("Inventory rollback flush unavailable");}
                catch(rollback:Error){trace("Inventory rollback",rollback.message);}
                throw failure;
            }
            // Match the native successful response's UI refresh without any
            // second charge, server request or real-money payment.
            try{
                if(sm.screenTopBar)sm.screenTopBar.refreshScreen(false,true);
                if(sm.isScreenOpened("screenWorkshop"))sm.screenWorkshop.onInventorySlotsBought();
                else if(sm.isScreenOpened("screenHangerUpgrade"))sm.screenHangerUpgrade.onInventorySlotsBought();
                if(!dm.isInventoryFull(true)&&Object(getDefinitionByName(PKG+"shop.BMShopManager")).gi().getFreePackagesAmount()>0)
                    sm.addScreen("screenUnclaimedBoxes");
            }catch(ui:Error){trace("Inventory expansion saved; refresh",ui.message);}
        }catch(e:Error){notice(sm,e.message);}
        finally{busy=false;}
    }
}
}
