package {
import flash.utils.getDefinitionByName;

// Explicit local arena currency. The native skill table is captured from the
// original initial response; only the earned daily coin amount is an estimate.
public class LocalArenaEconomy {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const DAILY_COINS:uint=__DAILY_COINS__;
    private static const DAILY_LIMIT:uint=__DAILY_LIMIT__;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function day():int {return int(new Date().time/86400000);}
    public static var status:String="local perks idle";
    private static function guest(dm:Object):Boolean {return dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.guestSharedObject && dm.myProfile;}
    private static function init(s:Object):void {
        if(!s.hasOwnProperty("coins")||!isFinite(Number(s.coins))||s.coins<0)s.coins=0;
        s.coins=Math.min(2000000000,Math.floor(s.coins));
        if(!s.hasOwnProperty("coinDay")||!isFinite(Number(s.coinDay))||Number(s.coinDay)<day()) {s.coinDay=day();s.dailyWins=0;}
        if(!s.hasOwnProperty("dailyWins")||!isFinite(Number(s.dailyWins)))s.dailyWins=0;
        s.dailyWins=Math.max(0,Math.min(DAILY_LIMIT,int(s.dailyWins)));
        if(!(s.skills is Array))s.skills=[];
    }
    public static function getState(dm:Object):Object {
        if(!guest(dm))return null;
        var root:Object=dm.guestSharedObject.data,s:Object=root.mechLocalArena;
        if(!s||s.version!=1) {s=LocalArena.fresh();root.mechLocalArena=s;}
        init(s);return s;
    }
    public static function sync(dm:Object):Boolean {
        try {
            var s:Object=getState(dm),m:Object=dm.playerSkillsManager;
            if(!s || !m || !m.arePlayerSkillsEnabled || !m.skillsData || m.skillsData.length!=24)return false;
            var levels:Array=[];
            for(var i:int=0;i<24;i++) {
                var v:Number=i<s.skills.length?Number(s.skills[i]):0;
                if(!isFinite(v)||v<0||v!=Math.floor(v))v=0;
                levels.push(Math.min(v,int(m.skillsData[i].levelsTotal)));
            }
            s.skills=levels;dm.myProfile.skills=levels.concat();dm.myProfile.arenaCoins=uint(s.coins);
            status="local perks "+s.coins+" coins";return true;
        }catch(e:Error){status="local perks "+e.message;return false;}
        return false;
    }
    // An explicit ADMIN action changes only the local shop currency. No
    // earned-win counters, rank, perks, gold, tokens or inventory are changed.
    public static function adminBalance(dm:Object):Number {
        if(!guest(dm))return NaN;
        var s:Object=dm.guestSharedObject.data.mechLocalArena;
        if(!s)return 0;
        if(s.version!=1)return NaN;
        var coins:Number=s.hasOwnProperty("coins")?Number(s.coins):0;
        return isFinite(coins)&&coins>=0&&coins<=2000000000&&coins==Math.floor(coins)?coins:NaN;
    }
    public static function adjustAdminCoins(dm:Object,delta:int):uint {
        var sm:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
        if(!guest(dm)||LocalArenaMatch.active||sm.isBattleOpened())throw Error("Finish the battle first.");
        var root:Object=dm.guestSharedObject.data,old:Object=root.mechLocalArena,s:Object=old;
        var before:Number=adminBalance(dm);
        if(!isFinite(before)||Math.abs(delta)>1000000000)throw Error("Local arena balance unavailable.");
        if(!s)s=LocalArena.fresh();
        if(s.pending)throw Error("Open Arena to clear an unfinished match first.");
        var hadCoins:Boolean=s.hasOwnProperty("coins"),priorNative:uint=dm.myProfile.arenaCoins;
        var next:Number=Math.max(0,Math.min(2000000000,before+delta));
        if(next==before)return uint(before);
        try {
            root.mechLocalArena=s;s.coins=next;dm.myProfile.arenaCoins=uint(next);
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Local arena storage unavailable.");
            status="ADMIN local arena coins "+next;
            return uint(next);
        }catch(e:Error) {
            if(hadCoins)s.coins=before;else delete s.coins;
            if(old)root.mechLocalArena=old;else delete root.mechLocalArena;
            dm.myProfile.arenaCoins=priorNative;
            try{dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
        }
        return uint(before);
    }
    public static function award(s:Object):uint {
        init(s);
        if(s.dailyWins>=DAILY_LIMIT)return 0;
        var before:Number=s.coins;
        s.dailyWins++;s.coins=Math.min(2000000000,Number(s.coins)+DAILY_COINS);
        return uint(s.coins-before);
    }
    // Captured base PvP win/loss values and one observed rank-19 high win.
    // Outside rank 19 retain the captured base, rather than invent a curve.
    // One local MIX per first five wins is an explicit offline estimate.
    public static function winGold(s:Object,rank:int):uint {
        return remainingWins(s)>0 && rank==19?3450:1000;
    }
    public static function remainingWins(s:Object):uint {init(s);return DAILY_LIMIT-s.dailyWins;}
    public static function nextCoins(s:Object):uint {return remainingWins(s)>0?Math.min(DAILY_COINS,2000000000-Number(s.coins)):0;}
    public static function summary(s:Object):String {
        init(s);return "LOCAL COINS "+s.coins+" • DAILY WINS "+s.dailyWins+"/"+DAILY_LIMIT;
    }
    // Native UI callback is invoked after one durable local transaction.
    public static function upgrade(id:uint,callback:Function):void {
        var dm:Object=data(),s:Object,m:Object,priorCoins:Number,priorLevels:Array;
        var changed:Boolean=false,ok:Boolean=false,error:String="";
        try {
            if(LocalArenaMatch.active||!sync(dm))throw Error("Local skill shop unavailable");
            s=getState(dm);m=dm.playerSkillsManager;
            if(id>=m.skillsData.length||!m.skillsData[id].isEnabled||m.isSkillMaxed(id))throw Error("Skill unavailable or maxed");
            var cost:uint=m.getNextLevelCost(id);
            if(cost==0||cost>s.coins)throw Error("Not enough local arena coins");
            priorCoins=s.coins;priorLevels=s.skills.concat();
            s.coins-=cost;s.skills[id]=uint(s.skills[id])+1;changed=true;
            if(!sync(dm))throw Error("Local skill data unavailable");
            dm.saveGuestData("local arena upgrade");
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Local skill storage unavailable");
            ok=true;status="local skill "+id+" level "+s.skills[id]+"; cost "+cost;
        }catch(e:Error){
            error=e.message;
            if(changed)try{s.coins=priorCoins;s.skills=priorLevels;sync(dm);dm.saveGuestData("local arena rollback");dm.guestSharedObject.flush();}catch(rollback:Error){}
            status="local skill "+error;
        }
        if(callback!=null)callback(id,ok,error);
    }

}
}
