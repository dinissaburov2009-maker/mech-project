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

    private static function persist(now:Number):void {
        var copy:Object = JSON.parse(JSON.stringify(slots));
        shift(copy,offset(now));
        disk.data.snapshot = JSON.stringify(copy);
        check(disk.flush() == "flushed", "storage pending");
    }

    private static function init(dm:Object, bm:Object):void {
        bm.parseRules(JSON.parse(DB));
        dm.generalSettings.enableBaseBuilding = 1;
        if (slots == null) {
            disk = SharedObject.getLocal("mechOfflineBase1");
            var data:Object;
            if (disk.data.snapshot) {
                data = JSON.parse(disk.data.snapshot);
                check(data[0] != null && data[0].type == 1, "invalid HQ");
                shift(data,-offset(bm.now));
            } else {
                data = {"0":{type:1,level:1,upgradeFinishTime:0},
                        "1":{type:2,level:1,upgradeFinishTime:0,lastCollectTime:bm.now}};
            }
            slots = data;
            persist(bm.now);
        }
        bm.state.updateFromData(slots);
        status = "ready";
    }

    // Recipes constrain the pool. Mixed-tier probabilities are not in the recording.
    private static function craft(dm:Object, recipe:int, count:int):Array {
        var pool:Array = [];
        var grade:int = recipe >= 16 ? 2 : (recipe >= 9 && recipe <= 13 ? 1 : 0);
        var bag:Object = dm.playerData1Inventory;
        var id:int = Math.max(1,int(dm.player1playerItemIDCounter));
        for each (var old:Object in bag) id = Math.max(id, int(old.playerItemID)+1);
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
            result.push({itemID:pick.itemID,playerItemID:id++,power:pick.power,colorID:0});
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
                    b.queueFinishTime=Math.max(now,b.queueFinishTime)+db.getItemFactoryProductionTimeSeconds(a)*n;
                    b.itemsInQueue+=n;
                } else if (op==5) {
                    check(a>0 && a<=b.itemsInQueue-ready,"cannot cancel");
                    cost=-int(bm.getItemFactoryProductionPriceForPlayer(b.itemTypeInQueue)*a);
                    b.itemsInQueue-=a;
                    b.queueFinishTime=Math.max(now,b.queueFinishTime-db.getItemFactoryProductionTimeSeconds(b.itemTypeInQueue)*a);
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
        var oldGold:Number=player.gold;
        var oldTokens:Number=player.tokens;
        var bonus:Number=player.tokens_bonus;
        var supporter:Number=player.tokens_supporter;
        var counter:Number=dm.player1playerItemIDCounter;
        var previous:Object=slots;
        var before:String=disk.data.snapshot;
        var added:Array=[];
        try {
            player.gold-=cost;
            if (tokens) player.removeFromTokens(tokens);
            for each (var item:Object in take) {
                dm.player1playerItemIDCounter=item.playerItemID;
                dm.addInventoryItem(1,dm.playerData1Inventory,item.itemID,0,dm.itemsDB[item.itemID].type,0,0,item.power);
                added.push(item.playerItemID);
            }
            slots=s;
            persist(now);
            try { dm.saveGuestData("base"); }
            catch (arity:ArgumentError) { dm.saveGuestData(); }
        } catch (err:Error) {
            slots=previous;
            player.gold=oldGold;
            if (tokens) { player.tokens=oldTokens; player.tokens_bonus=bonus; player.tokens_supporter=supporter; }
            for each (var index:int in added) delete dm.playerData1Inventory[index];
            dm.player1playerItemIDCounter=counter;
            disk.data.snapshot=before;
            disk.flush();
            throw err;
        }
        status="saved " + op;
        bm.updateState(s);
        if (take.length) bm.handleGenericError("Items +"+take.length);
    }
}
}
