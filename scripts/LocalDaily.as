package {
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
import flash.display.Sprite;
import flash.display.DisplayObject;
import flash.events.MouseEvent;
import flash.geom.Rectangle;

// The captured original 21-slot login calendar, with a local once-per-UTC-day
// claim and a durable guest transaction. The original streak reset policy was
// not captured; on a missed day the next unclaimed slot is retained locally.
public class LocalDaily {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var openedDay:int=-1;
    private static var pendingOpen:Boolean;
    private static var claiming:Boolean;
    private static var prepaid:Object;
    public static var status:String="daily idle";
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function sc():Object {return getDefinitionByName(PKG+"BMScreensManager");}
    private static function day():int {return int(new Date().time/86400000);}
    private static function state(dm:Object):Object {
        var root:Object=dm.guestSharedObject.data;
        if(!root.mechDailyLogin || root.mechDailyLogin.version!=1)
            root.mechDailyLogin={version:1,nextSlot:1,lastDay:-1};
        return root.mechDailyLogin;
    }
    private static function active(dm:Object):Boolean {
        return dm.player1PlayerID==dm.LOCAL_PLAYER_ID &&
            !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    // Called at the native hangar refresh. Let transition and other reward
    // popups finish first. Never interrupt a battle, tutorial or other screen.
    public static function maybeOpen():void {
        if(pendingOpen || openedDay==day())return;
        pendingOpen=true;
        setTimeout(checkHangar,1500,8);
    }
    private static function checkHangar(retries:int):void {
        pendingOpen=false;
        try {
            var dm:Object=data(), sm:Object=screens();
            if(!active(dm)||!dm.guestSharedObject||!dm.dailyLoginStreakData||openedDay==day())return;
            var s:Object=state(dm);
            if(s.lastDay>=day())return;
            var targets:Array=sm.getTargetScreens();
            if(targets.indexOf(sc().SCR_MAIN_MENU)>=0 &&
                !sm.isScreenOpened(sc().SCR_DAILY_LOGIN_STREAK_BONUS)) {
                open();
                if(sm.isScreenOpened(sc().SCR_DAILY_LOGIN_STREAK_BONUS))openedDay=day();
                return;
            }
            if(retries>0 && sm.isScreenOpened(sc().SCR_MAIN_MENU)){
                pendingOpen=true;setTimeout(checkHangar,1500,retries-1);
            }
        } catch(e:Error) {status="daily auto "+e.message;}
    }
    public static function open():void {
        var dm:Object=data(), sm:Object=screens();
        if(!active(dm))return;
        var s:Object=state(dm), slot:int=int(s.nextSlot);
        if(s.lastDay>=day()) {status="daily already claimed";return;}
        var row:Object=dm.dailyLoginStreakData[slot];
        if(!row || slot<1 || slot>21) {status="daily row missing";return;}
        try {
            var R:Class=getDefinitionByName("net.battleMechsMulti.data.BMRewardData") as Class;
            dm.dailyLoginStreakBonus.dailyLoginStreak=slot;
            dm.dailyLoginStreakBonus.reward=new R(row);
            sm.addScreen(sc().SCR_DAILY_LOGIN_STREAK_BONUS);
            sm.screenDailyLoginStreakBonus.refreshScreen();
            // Originally shown on the welcome screen (bottom layer). Local
            // guests are already in the hangar, so put the native calendar
            // above it until the reward is claimed.
            sm.readdScreenIntoTopLayer(sc().SCR_DAILY_LOGIN_STREAK_BONUS);
            // Native mobile clicks are normally routed through the welcome
            // screen manager. At the hangar a stale native reward/animation
            // target can consume a tap. Make the visible calendar itself the
            // modal hit region and retain the exact atomic claim guard.
            var calendar:Object=sm.screenDailyLoginStreakBonus;
            var oldHit:DisplayObject=calendar.getChildByName("localDailyHit");
            if(oldHit)calendar.removeChild(oldHit);
            var area:Rectangle=calendar.getBounds(calendar);
            var hit:Sprite=new Sprite();hit.name="localDailyHit";hit.buttonMode=true;
            hit.graphics.beginFill(0,0);
            hit.graphics.drawRect(area.x,area.y,area.width,area.height);
            hit.graphics.endFill();calendar.addChild(hit);
            hit.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void {
                event.stopImmediatePropagation();
                if(sm.isScreenOpened(sc().SCR_DAILY_LOGIN_STREAK_BONUS))claim(calendar);
            });
            status="daily day "+slot;
        } catch(e:Error) {status="daily open "+e.message;}
    }
    public static function consume(owner:Object,row:Object):Boolean {
        if(!prepaid || !row || row.type!=prepaid.type || row.amount!=prepaid.amount) return false;
        var sm:Object=screens();
        if(sm.screenDisplayReward!==owner || prepaid.owner && prepaid.owner!==owner) return false;
        prepaid=null;
        if(sm.screenTopBar)sm.screenTopBar.refreshScreen(false,true);
        return true;
    }
    public static function claim(screen:Object):void {
        if(claiming)return;
        claiming=true;
        var dm:Object=data(), sm:Object=screens();
        try {
            if(!active(dm))return;
            var s:Object=state(dm), slot:int=int(s.nextSlot);
            if(s.lastDay>=day())return;
            var row:Object=dm.dailyLoginStreakData[slot];
            if(!row || slot<1 || slot>21)throw Error("Daily reward unavailable");
            var prof:Object=dm.myProfile,player:Object=dm.myPlayerData;
            var gold:Number=row.gold>0?row.gold:0,tokens:Number=row.tokens>0?row.tokens:0,
              fuel:Number=row.battleCredits>0?row.battleCredits:0;
            // Native fixed-items reward uses BMShopManager.CUSTOM_ITEMS_BOX_ID.
            var cards:Array=[],ids:Array=[],dailyBoxIDs:Array=[], box:int=1001;
            if(row.boxes)for each(var val:Object in row.boxes) {
                box=int(val);if(box!=1&&box!=2)throw Error("Unknown original daily box");
                cards.push(OfflineCatalog.boxPick(box==1,false,Math.random(),Math.random()));dailyBoxIDs.push(box);
            }
            if(row.items)for each(var fixed:Object in row.items) {
                var item:int=int(fixed.data.itemID);
                if(item!=11691 || !OfflineCatalog.imported(item))throw Error("Unknown fixed daily reward");
                cards.push(item);
            }
            if((gold>0?1:0)+(tokens>0?1:0)+(fuel>0?1:0)+(cards.length>0?1:0)!=1)
                throw Error("Unexpected captured daily reward");
            var deferred:Boolean=cards.length>0&&!LocalPendingBoxes.fits(dm,cards);
            if(deferred&&dailyBoxIDs.length!=cards.length)throw Error("Inventory full");
            var pendingBefore:*=LocalPendingBoxes.backup(dm),packages:Array=prof.freePackages.concat();
            var old:Object={gold:prof.gold,tokens:prof.tokens,bonus:prof.tokens_bonus,fuel:prof.battleCredits,
                count:player.items.length,counter:player.playerItemIDCounter,newCount:prof.newItemsPurchased.length};
            var previous:Object=JSON.parse(JSON.stringify(s));
            try {
                prof.gold+=gold;prof.tokens+=tokens;prof.tokens_bonus+=tokens;prof.battleCredits+=fuel;
                if(deferred)for(var j:int=0;j<cards.length;j++)LocalPendingBoxes.enqueue(dm,dailyBoxIDs[j],[cards[j]],"daily");
                else for each(var id:int in cards) ids.push(dm.addPlayerItemDataToInventory(dm.player1PlayerID,id,0,0,0,0));
                s.lastDay=day();s.nextSlot=slot==21?1:slot+1;
                dm.saveGuestData("local daily login");
                if(dm.guestSharedObject.flush()!="flushed"||dm.guestSharedObject.data.profile.gold!=prof.gold||
                    dm.guestSharedObject.data.profile.tokens!=prof.tokens||dm.guestSharedObject.data.profile.battleCredits!=prof.battleCredits||
                    dm.guestSharedObject.data.items.length!=player.items.length||dm.guestSharedObject.data.profile.freePackages!=prof.getFreePackagesString()||!LocalPendingBoxes.verify(dm))throw Error("Daily storage unavailable");
            } catch(failure:Error) {
                prof.gold=old.gold;prof.tokens=old.tokens;prof.tokens_bonus=old.bonus;prof.battleCredits=old.fuel;
                player.items.length=old.count;player.playerItemIDCounter=old.counter;player.updateExistingPlayerItemIDs();
                prof.newItemsPurchased.length=old.newCount;dm.guestSharedObject.data.mechDailyLogin=previous;
                prof.freePackages=packages;LocalPendingBoxes.restore(dm,pendingBefore);
                dm.saveGuestData("local daily rollback");
                throw failure;
            }
            screen.removeMe();
            if(deferred) {
                sm.addScreen(sc().SCR_GET_ITEMS_NO_SPACE);
            } else if(cards.length) {
                sm.addScreen(sc().SCR_ITEM_CARDS);
                sm.screenItemCards.refreshScreen(cards,ids,box);
            } else {
                var kind:String=gold>0?"gold":tokens>0?"tokens":"battleCredits",
                  amount:Number=gold>0?gold:tokens>0?tokens:fuel;
                prepaid={type:kind,amount:amount};
                var R:Class=getDefinitionByName("net.battleMechsMulti.data.BMRewardData") as Class;
                dm.giveRewardPopup(new R(row),"LocalDaily",false);
                if(prepaid)prepaid.owner=sm.screenDisplayReward;
            }
            status="daily claimed "+slot;
        } catch(e:Error) {status="daily claim "+e.message;try{screen.removeMe();}catch(closeError:Error){}sm.screenConfirmation.displayCustomMessage(e.message);}
        finally {claiming=false;}
    }
}
}
