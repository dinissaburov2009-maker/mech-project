// STAGED: pure local RAID ledger. No wallet mutation, server call, UI hook,
// or native result hook until the full-map driver proves completion.
// Week/day are logical values supplied by the future captured-clock adapter.
package {
public class LocalRaidProgress {
    public static const DAYS:int=6;
    public static const MAX_SCORE:int=1000000; // safety bound, NOT original score cap
    public static const MAX_ID:int=2147483647;
    private static function integral(n:*,min:Number,max:Number):Boolean {
        return typeof n=="number"&&isFinite(n)&&n==Math.floor(n)&&n>=min&&n<=max;
    }
    public static function fresh(week:int,day:int):Object {
        if(!integral(week,0,MAX_ID)||!integral(day,0,DAYS))throw Error("Invalid RAID clock");
        return {version:1,week:week,day:day,clockWeek:week,clockDay:day,tier:0,
            best:[0,0,0,0,0,0],wonDay:[-1,-1,-1,-1,-1,-1],
            nextID:1,lastSettled:0,pending:null,archive:[]};
    }
    public static function clone(s:Object):Object {
        return JSON.parse(JSON.stringify(s));
    }
    public static function valid(s:Object):Boolean {
        if(!s||s.version!==1||!integral(s.week,0,MAX_ID)||!integral(s.day,0,DAYS)||
            !integral(s.clockWeek,s.week,MAX_ID)||!integral(s.clockDay,0,DAYS)||
            (s.clockWeek==s.week&&s.clockDay<s.day)||
            !integral(s.tier,0,DAYS-1)||!integral(s.nextID,1,MAX_ID)||
            !integral(s.lastSettled,0,s.nextID-1)||
            !(s.best is Array)||s.best.length!=DAYS||!(s.wonDay is Array)||s.wonDay.length!=DAYS||
            !(s.archive is Array)||s.archive.length>4||!s.hasOwnProperty("pending"))return false;
        for(var i:int=0;i<DAYS;i++){
            if(!integral(s.best[i],0,MAX_SCORE)||!integral(s.wonDay[i],-1,DAYS-1)||
                (s.best[i]>0)!=(s.wonDay[i]>=0)||s.wonDay[i]>s.day||
                (i<s.tier&&s.wonDay[i]<0)||(i>s.tier&&s.wonDay[i]>=0)||
                (i>0&&s.wonDay[i]>=0&&s.wonDay[i]<=s.wonDay[i-1]))return false;
        }
        var previousWeek:int=-1;
        for each(var a:Object in s.archive){
            if(!a||!integral(a.week,0,s.week-1)||a.week<=previousWeek||!integral(a.total,0,DAYS*MAX_SCORE)||
                !(a.best is Array)||a.best.length!=DAYS)return false;
            var sum:int=0;
            for each(var n:* in a.best){
                if(!integral(n,0,MAX_SCORE))return false;
                sum+=n;
            }
            if(sum!=a.total)return false;
            previousWeek=a.week;
        }
        if(s.pending!==null){
            var p:Object=s.pending;
            if(!p||p.week!=s.week||p.day!=s.day||p.tier!=s.tier||p.day>=DAYS||
                p.id!==s.nextID-1||p.id!==s.lastSettled+1||!(p.mapKey is String)||
                p.mapKey.length==0||p.mapKey.length>128)return false;
        }else if(s.lastSettled!==s.nextID-1)return false;
        return true;
    }
    public static function total(s:Object):int {
        var n:int=0;
        for each(var score:Number in s.best)n+=score;
        return n;
    }
    private static function require(s:Object):void {
        if(!valid(s))throw Error("Invalid local RAID progress; preserve original save");
    }
    private static function later(week:int,day:int,oldWeek:int,oldDay:int):Boolean {
        return week>oldWeek||(week==oldWeek&&day>oldDay);
    }
    // Never rewind logical calendar; an active attempt pins its opening week,
    // day and tier until terminal, then the deferred clock is applied.
    public static function observe(s:Object,week:int,day:int):void {
        require(s);
        if(!integral(week,0,MAX_ID)||!integral(day,0,DAYS))throw Error("Invalid RAID clock");
        if(later(week,day,s.clockWeek,s.clockDay)){s.clockWeek=week;s.clockDay=day;}
        applyClock(s);
    }
    private static function applyClock(s:Object):void {
        if(s.pending)return;
        if(s.clockWeek>s.week){
            s.archive.push({week:s.week,total:total(s),best:s.best.concat()});
            while(s.archive.length>4)s.archive.shift();
            s.week=s.clockWeek;s.day=s.clockDay;s.tier=0;
            s.best=[0,0,0,0,0,0];s.wonDay=[-1,-1,-1,-1,-1,-1];
        }else if(s.clockDay>s.day){
            // A missed day never grants a skipped tier. Exactly one prior
            // earned win may unlock the next tier on a later playable day.
            if(s.clockDay<DAYS&&s.tier<DAYS-1&&s.wonDay[s.tier]>=0&&s.wonDay[s.tier]<s.clockDay)s.tier++;
            s.day=s.clockDay;
        }
    }
    public static function canStart(s:Object):Boolean {
        return valid(s)&&!s.pending&&s.day<DAYS&&s.nextID<MAX_ID;
    }
    // mapKey must be supplied by a trusted *full native map* driver, not the
    // 1v1 ghost practice. Scratch ledger must be durably committed by caller.
    public static function reserve(s:Object,mapKey:String):Object {
        require(s);
        if(!canStart(s)||!mapKey||mapKey.length>128)return null;
        s.pending={id:s.nextID++,week:s.week,day:s.day,tier:s.tier,mapKey:mapKey};
        return clone(s.pending);
    }
    private static function matches(p:Object,t:Object):Boolean {
        return p&&t&&p.id===t.id&&p.week===t.week&&p.day===t.day&&p.tier===t.tier&&p.mapKey===t.mapKey;
    }
    // Result is a proposal only. The future driver has to prove *all*
    // required encounters cleared, compute a documented local score and
    // atomically persist wallet+ledger. No score/reward formula is invented.
    public static function finish(s:Object,t:Object,won:Boolean,score:Number,fullMapProven:Boolean):Object {
        require(s);
        if(!matches(s.pending,t))return null;
        if(won&&(!fullMapProven||!integral(score,1,MAX_SCORE)))return null;
        if(!won&&score!=0)return null;
        var tier:int=s.pending.tier,first:Boolean=false,newBest:Boolean=false;
        if(won){
            first=s.wonDay[tier]<0;
            if(first)s.wonDay[tier]=s.pending.day;
            if(score>s.best[tier]){s.best[tier]=score;newBest=true;}
        }
        var result:Object={id:t.id,week:t.week,day:t.day,tier:tier,
            firstClear:first,newBest:newBest,best:s.best[tier],total:total(s)};
        s.lastSettled=t.id;s.pending=null;
        applyClock(s);
        return result;
    }
}
}
