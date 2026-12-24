package {
import flash.net.SharedObject;
import flash.utils.getDefinitionByName;

// Local guest only. Save deadlines as wall time, present them in client time.
public class LocalBase {
    private static var slots:Object;
    private static var disk:SharedObject;
    private static var busy:Boolean;
    public static var status:String = "waiting";
    private static const DB:String = __BASE_RULES__;

    private static function check(ok:Boolean, message:String):void {
        if (!ok) throw new Error(message);
    }

    private static function shift(s:Object, delta:Number):void {
        for each (var b:Object in s)
            for each (var k:String in ["lastCollectTime","upgradeFinishTime","queueFinishTime"])
                if (b[k] > 0) b[k] += delta;
    }

    private static function offset(now:Number):Number {
        return Math.floor((new Date()).time / 1000) - now;
    }

    private static function snapshot(now:Number):String {
        var copy:Object=JSON.parse(JSON.stringify(slots));
        shift(copy,offset(now));
        return JSON.stringify(copy);
    }
    private static function mirror(value:String):void {
        try {disk.data.snapshot=value;disk.flush();}
        catch(e:Error) {trace("Old base state mirror",e.message);}
    }
    private static function init(dm:Object, bm:Object):void {
        bm.parseRules(JSON.parse(DB));
        dm.generalSettings.enableBaseBuilding = 1;
        var root:Object=dm.guestSharedObject.data;
        if(!disk) disk=SharedObject.getLocal("mechOfflineBase1");
        if (slots == null || !root.mechBaseSnapshot) {
            var data:Object;
            // Upgrade once from the previous independent storage. If the
            // profile was explicitly reset during this app session, do not
            // resurrect the earlier cached base.
            var saved:String=root.mechBaseSnapshot ? String(root.mechBaseSnapshot) :
                slots==null&&disk.data.snapshot ? String(disk.data.snapshot) : null;
            if (saved) {
                data = JSON.parse(saved);
                check(data[0] != null && data[0].type == 1, "invalid HQ");
                shift(data,-offset(bm.now));
            } else {
                data = {"0":{type:1,level:1,upgradeFinishTime:0},
                        "1":{type:2,level:1,upgradeFinishTime:0,lastCollectTime:bm.now}};
            }
            slots = data;
            root.mechBaseSnapshot=snapshot(bm.now);
            check(dm.guestSharedObject.flush()=="flushed","base storage pending");
            mirror(root.mechBaseSnapshot);
        }
        bm.state.updateFromData(slots);
        status = "ready";
    }

    // Recipes constrain the pool. Mixed-tier probabilities are not in the recording.
    private static function craft(dm:Object, recipe:int, count:int):Array {
        var pool:Array = [];
        var grade:int = recipe >= 16 ? 2 : (recipe >= 9 && recipe <= 13 ? 1 : 0);
        for each (var it:Object in dm.itemsDB) {
            if (!it || it.itemID <= 0 || !it.type) continue;
            var t:String = it.type;
            var rank:int = it.specialStatus;
            if (recipe == 15) {
                if (t.toLowerCase().indexOf("kit") < 0) continue;
            } else {
                if (rank != grade && !((recipe==2 || recipe==10 || recipe==20) && rank==grade+1)) continue;
                var body:Boolean = t=="torso" || t=="leg";
                var gun:Boolean = t=="sideWeapon" || t=="topWeapon";
                var special:Boolean = ["drone","module","teleport","charge","hook","shield"].indexOf(t)>=0;
                if (!body && !gun && !special) continue;
                if ([5,11,17].indexOf(recipe)>=0 && !body) continue;
                if ([6,12,18].indexOf(recipe)>=0 && !gun) continue;
                if ([7,13,19].indexOf(recipe)>=0 && !special) continue;
            }
            pool.push(it);
        }
        check(pool.length>0, "no local items for recipe");
        var result:Array = [];
        while (count-- > 0) {
            var pick:Object = pool[int(Math.random()*pool.length)];
            result.push(pick.itemID);
        }
        return result;
    }

    public static function run(op:int, menu:Object, pos:int=0, arg:int=0, qty:int=0):void {
        if (busy) return;
        busy = true;
        var bm:Object;
        try {
            var dm:Object = Object(getDefinitionByName("net.battleMechsMulti.managers.BMDataManager")).getInstance();
            bm = dm.baseBuildingManager;
            if (op==0) {
                init(dm,bm);
                menu.mcBaseButton.visible = bm.isEnabled;
                menu.mcUpgradeSmallButton.visible = bm.isEnabled;
                menu.mcUpgradeButton.visible = !bm.isEnabled;
                return;
            }
            if (!slots) init(dm,bm);
            applyAction(dm,bm,op,pos,arg,qty);
        } catch (e:Error) {
            status = op + " " + e.message;
            trace("local base error " + status);
            if (op && bm) {
                try { bm.handleGenericError("BASE: "+status); } catch (ignored:Error) {}
            }
        } finally { busy = false; }
    }

    // Same production time as BMBaseBuildingManager's private native
    // helper, so the visual ready-count and local queue use the same clock.
    private static function productionSeconds(dm:Object,bm:Object,recipe:int):int {
        var seconds:uint=bm.db.getItemFactoryProductionTimeSeconds(recipe);
        var skills:Object=dm.playerSkillsManager;
        var id:int=skills.getSkillIDByType("baseCraftingTime");
        var bonus:Number=id>-1 ? skills.getSkillCurrentLevelBonus(dm.player1PlayerID,id) : 0;
        return Math.max(1,int(Math.ceil(seconds*(100-bonus)/100)));
    }

    private static function checkAwardSpace(dm:Object,player:Object,take:Array):void {
        var limit:Object=player.inventorySizeState;
        if (!limit || limit.maxSize<=0 || limit.isInGracePeriod()) return;
        var added:int=0;
        var ignoreKits:Boolean=dm.getGeneralSetting("ignoreKitsForInventoryLimit",1)!=0;
        for each (var id:int in take) {
            if (!ignoreKits || dm.itemsDB[id].type!="kit") added++;
        }
        check(dm.getNumOfInventoryItemsForInventorySize()+added<=limit.maxSize,"Inventory full");
    }

    // The native BaseBuilding reward handler displays item cards. We have
    // already awarded and saved these exact IDs, so show the cards only:
    // never call handleGotRewardData again (would duplicate the inventory).
    private static function showFactoryRewards(dm:Object,take:Array,ids:Array):void {
        var C:Class=getDefinitionByName("net.battleMechsMulti.managers.BMScreensManager") as Class;
        var D:Class=getDefinitionByName("net.battleMechsMulti.managers.BMDataManager") as Class;
        var screens:Object=Object(C).getInstance();
        screens.addScreen(Object(C).SCR_ITEM_CARDS);
        screens.screenItemCards.refreshScreen(take,ids,Object(D).REGULAR_GACHA_MACHINE_ID,false,false);
        if (screens.isScreenOpened(Object(C).SCR_HANGER_UPGRADE)) screens.screenHangerUpgrade.onInventoryChanged();
    }

    private static function applyAction(dm:Object,bm:Object,op:int,p:int,a:int,n:int):void {
        var s:Object = JSON.parse(JSON.stringify(slots));
        var b:Object = s[p];
        var now:uint = bm.now;
        var db:Object = bm.db;
        var cost:Number = 0;
        var tokens:int = 0;
        var ready:int = 0;
        var take:Array = [];
        var player:Object = dm.myProfile;
        check(p>=0 && p<=8 && (op==1 || b!=null), "invalid slot");
        if (op==1 || op==2) {
            if (op==1) {
                check(b==null && p>0 && (a==2 || a==3) && bm.canBuildInstanceOfStructure(a)
                    && !bm.isAnyStructureUpgrading(), "cannot build");
                b = {type:a,level:0,itemsInQueue:0,itemTypeInQueue:1,queueFinishTime:0};
                s[p] = b;
            } else check(bm.getStructureUpgradeState(p)==0,"cannot upgrade");
            cost = db.getGoldRequiredToUpgradeStructure(b.type,b.level);
            b.upgradeFinishTime = now + db.getSecondsRequiredToUpgradeStructure(b.type,b.level);
            if (b.type==2) b.lastCollectTime = b.upgradeFinishTime;
            b.level++;
        } else if (op==7) {
            check(p>0 && a>0 && a<=8 && a!=p,"invalid move");
            if (s[a]) s[p]=s[a]; else delete s[p];
            s[a]=b;
        } else if (op==6 && b.upgradeFinishTime>now) {
            tokens = bm.getCostTokensToSkipStructure(p);
            check(tokens==a,"skip cost changed");
            b.upgradeFinishTime=now;
            if (b.type==2) b.lastCollectTime=now;
        } else {
            check(b.upgradeFinishTime<=now,"construction active");
            if (op==3 && b.type==2) {
                cost = -int(bm.getGoldReadyToBeCollected(p));
                check(cost<0,"mine empty");
                b.lastCollectTime=now;
            } else {
                check(b.type==3,"factory required");
                ready=bm.getNumberOfItemsReadyToBeCollected(p);
                if (op==4) {
                    check(a>0 && a<=b.level && n>0 && n<=1000 && b.itemsInQueue+n<=1000
                        && (!b.itemsInQueue || b.itemTypeInQueue==a),"invalid queue");
                    cost=bm.getItemFactoryProductionPriceForPlayer(a)*n;
                    b.itemTypeInQueue=a;
                    b.queueFinishTime=Math.max(now,b.queueFinishTime)+productionSeconds(dm,bm,a)*n;
                    b.itemsInQueue+=n;
                } else if (op==5) {
                    check(a>0 && a<=b.itemsInQueue-ready,"cannot cancel");
                    cost=-int(bm.getItemFactoryProductionPriceForPlayer(b.itemTypeInQueue)*a);
                    b.itemsInQueue-=a;
                    b.queueFinishTime=Math.max(now,b.queueFinishTime-productionSeconds(dm,bm,b.itemTypeInQueue)*a);
                } else {
                    check(op==3 || op==6,"invalid operation");
                    if (op==6) {
                        tokens=bm.getCostTokensToSkipStructure(p);
                        check(tokens==a,"skip cost changed");
                        ready=b.itemsInQueue;
                        b.queueFinishTime=now;
                    }
                    check(ready>0,"nothing ready");
                    take=craft(dm,b.itemTypeInQueue,ready);
                    b.itemsInQueue-=ready;
                }
            }
        }
        check(cost<=player.gold && (!tokens || tokens<=player.tokens),"insufficient funds");
        if (take.length) checkAwardSpace(dm,player,take);
        var oldGold:Number=player.gold;
        var oldTokens:Number=player.tokens;
        var bonus:Number=player.tokens_bonus;
        var supporter:Number=player.tokens_supporter;
        // Same inventory path as the local shop.
        var holder:Object=dm.myPlayerData;
        var length:int=holder.items.length;
        var counter:uint=holder.playerItemIDCounter;
        var oldNew:int=player.newItemsPurchased.length;
        var awardedIDs:Array=[];
        var previous:Object=slots;
        var before:String=dm.guestSharedObject.data.mechBaseSnapshot;
        try {
            player.gold-=cost;
            if (tokens) player.removeFromTokens(tokens);
            for each (var itemID:int in take)
                awardedIDs.push(dm.addPlayerItemDataToInventory(dm.player1PlayerID,itemID,0,0,0,0));
            slots=s;
            dm.guestSharedObject.data.mechBaseSnapshot=snapshot(now);
            try { dm.saveGuestData("base"); }
            catch (arity:ArgumentError) { dm.saveGuestData(); }
            check(dm.guestSharedObject.flush()=="flushed" &&
                  dm.guestSharedObject.data.profile.gold==player.gold &&
                  dm.guestSharedObject.data.profile.tokens==player.tokens &&
                  dm.guestSharedObject.data.items.length==holder.items.length,
                  "base guest transaction unavailable");
            mirror(dm.guestSharedObject.data.mechBaseSnapshot);
        } catch (err:Error) {
            slots=previous;
            player.gold=oldGold;
            if (tokens) { player.tokens=oldTokens; player.tokens_bonus=bonus; player.tokens_supporter=supporter; }
            holder.items.length=length;
            holder.playerItemIDCounter=counter;
            holder.updateExistingPlayerItemIDs();
            player.newItemsPurchased.length=oldNew;
            dm.guestSharedObject.data.mechBaseSnapshot=before;
            try {dm.saveGuestData("base-rollback");}
            catch(arity:ArgumentError) {dm.saveGuestData();}
            mirror(before);
            throw err;
        }
        status="saved " + op;
        bm.updateState(s);
        if (take.length) {
            try { showFactoryRewards(dm,take,awardedIDs); }
            catch(uiError:Error) {
                trace("Local factory reward display",uiError.message);
                bm.handleGenericError("Items +"+take.length);
            }
        }
    }
}
}
