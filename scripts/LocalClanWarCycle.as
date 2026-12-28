// Disabled local war calendar/transaction coordinator. Distinct from Clan
// weekly Arena wins, Titan, Raid and ranked Arena. No wallet/relic grants.
package {
public class LocalClanWarCycle {
    public static const KEY:String="mechLocalClanWarV1";
    private static const MAX:Number=2147483647;
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)===n&&n>=lo&&n<=hi;
    }
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    private static function copy(x:Object):Object {return JSON.parse(JSON.stringify(x));}
    private static function same(a:Object,b:Object):Boolean {return JSON.stringify(a)===JSON.stringify(b);}
    private static function key(v:*):Boolean {return v is String&&/^[A-Za-z0-9._:-]{1,120}$/.test(v);}
    private static function phase(day:int):int {return day<=3?0:day<=5?1:2;}
    private static function currentClock(s:Object):Object {return {week:s.clockWeek,day:s.clockDay,phase:phase(s.clockDay)};}
    private static function validLast(x:Object,week:Number):Boolean {
        if(!x||!integral(x.week,0,week-1)||!key(x.clan)||!x.summary||x.summary.local!==true||
            x.summary.scope!==LocalClanWarModel.SCOPE||x.summary.closed!==true||
            ["win","loss","tie","unresolved"].indexOf(x.summary.outcome)<0||
            !LocalClanWarModel.validSummary(x.summary))return false;
        var p:Object=x.prize;
        return p===null||(p&&p.scope===LocalClanWarModel.SCOPE&&p.provenance==="local-preview"&&
            p.claimable===false&&p.week===x.week&&integral(p.box,900,905)&&integral(p.clanCoins,0,MAX));
    }
    public static function valid(s:Object):Boolean {
        if(!s||s.version!==1||s.scope!==LocalClanWarModel.SCOPE||!key(s.owner)||
            !integral(s.anchor,0,8640000000000000)||!integral(s.revision,0,MAX-1)||
            !integral(s.clockWeek,0,MAX)||!integral(s.clockDay,1,7)||!integral(s.lastRegistered,-1,s.clockWeek)||
            !LocalClanWarModel.validSettings(s.settings)||!s.hasOwnProperty("current")||!s.hasOwnProperty("lastWar"))return false;
        if(s.lastWar!==null&&!validLast(s.lastWar,s.lastRegistered))return false;
        if(s.current===null)return s.lastRegistered===-1&&s.lastWar===null;
        return LocalClanWarModel.valid(s.current)&&LocalClanWarModel.validSettings(s.current.settings)&&s.current.owner===s.owner&&
            s.current.week===s.lastRegistered&&s.current.clockWeek===s.clockWeek&&s.current.clockDay===s.clockDay;
    }
    // Local documented epoch, not an asserted original server reset. Native
    // owner pins it once on creating this offline mode.
    public static function fresh(owner:String,anchor:Number,now:Number,settings:Object):Object {
        need(key(owner)&&LocalClanWarModel.validSettings(settings),"Invalid local War initialization");
        var c:Object=LocalClanWarModel.clockAt(now,anchor);
        var s:Object={version:1,scope:LocalClanWarModel.SCOPE,owner:owner,anchor:anchor,revision:0,settings:copy(settings),
            clockWeek:c.week,clockDay:c.day,lastRegistered:-1,current:null,lastWar:null};
        need(valid(s),"Invalid fresh War cycle");return s;
    }
    private static function at(s:Object,now:Number):Object {
        need(valid(s),"Invalid durable War cycle; preserve it");
        var n:Object=copy(s),c:Object=LocalClanWarModel.clockAt(now,s.anchor);
        if(c.week>n.clockWeek||c.week===n.clockWeek&&c.day>n.clockDay){n.clockWeek=c.week;n.clockDay=c.day;}
        if(n.current)n.current=LocalClanWarModel.observe(n.current,currentClock(n));
        need(valid(n),"Invalid observed War cycle");return n;
    }
    // Each transaction carries exact old JSON + revision for same-call
    // compare-and-commit. Not persisted; stale after any commit.
    private static function tx(s:Object,n:Object,result:Object=null):Object {
        need(s.revision<MAX-1,"War revision exhausted");
        n.revision=s.revision+1;need(valid(n),"Invalid proposed War cycle");
        return {state:n,expectedRevision:s.revision,expected:JSON.stringify(s),result:result};
    }
    public static function matchesBase(s:Object,p:Object):Boolean {
        return valid(s)&&p&&p.expectedRevision===s.revision&&p.expected===JSON.stringify(s)&&valid(p.state)&&
            p.state.revision===s.revision+1&&p.state.owner===s.owner&&p.state.anchor===s.anchor;
    }
    public static function observe(s:Object,now:Number):Object {return tx(s,at(s,now));}
    // Cannot leave/rejoin or change clan to reset current week's attacks.
    // Missed registration is not backdated. Preserve final previous War
    // summary at the next registration; preview is never a claim.
    public static function register(s:Object,now:Number,clan:String,level:int,eligible:Boolean,allies:Array,enemies:Array,tier:String):Object {
        var n:Object=at(s,now);
        if(phase(n.clockDay)!==0||n.clockWeek<=n.lastRegistered||n.current&&!n.current.closed)return null;
        var last:Object=n.current;
        if(last)n.lastWar={week:last.week,clan:last.clan,summary:LocalClanWarModel.summary(last),prize:LocalClanWarModel.prizePreview(last)};
        n.current=LocalClanWarModel.fresh(n.settings,currentClock(n),clan,n.owner,level,eligible,allies,enemies,tier);
        n.lastRegistered=n.clockWeek;return tx(s,n);
    }
    // Original preparation allows changing defense mechs. Update only the
    // owner's frozen team in the same joined local clan, never reroll enemy
    // lineup or change after round 1 starts. The driver validates actual
    // owner readiness and catalog before call.
    public static function updateDefense(s:Object,now:Number,clan:String,level:int,eligible:Boolean,team:Object):Object {
        var n:Object=at(s,now);
        if(!n.current||n.current.clan!==clan||n.current.closed||n.current.pending||
            phase(n.current.day)!==0||n.current.attacks.length!==0||!LocalClanWarModel.validTeam(team))return null;
        var allies:Array=copy(n.current.allies) as Array;
        for each(var a:Object in allies)if(a.id===n.owner)a.team=copy(team);
        n.current=LocalClanWarModel.fresh(n.settings,currentClock(n),clan,n.owner,level,eligible,allies,n.current.enemies,n.current.baseTier);
        return tx(s,n);
    }
    public static function reserve(s:Object,now:Number,clan:String,actor:String,target:String,route:String,offense:Object=null):Object {
        var n:Object=at(s,now);
        if(!n.current||n.current.clan!==clan)return null;
        var r:Object=LocalClanWarModel.reserve(n.current,currentClock(n),actor,target,route,offense);
        if(!r)return null;
        n.current=r.state;return tx(s,n,r.ticket);
    }
    // Finish old-round pending even if the logical clock has advanced or the
    // owner leaves after reservation. It cannot grant a new clan reward.
    public static function finish(s:Object,now:Number,ticket:Object,terminal:Object):Object {
        var n:Object=at(s,now);if(!n.current)return null;
        var r:Object=LocalClanWarModel.finish(n.current,ticket,terminal);
        if(!r)return null;
        n.current=r.state;return tx(s,n,r.result);
    }
    public static function abandon(s:Object,now:Number,ticket:Object,confirmed:Boolean):Object {
        if(!confirmed)return null;
        var n:Object=at(s,now);if(!n.current)return null;
        var r:Object=LocalClanWarModel.abandon(n.current,ticket);
        if(!r)return null;
        n.current=r.state;return tx(s,n,r.result);
    }
}
}
