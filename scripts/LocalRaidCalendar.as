// Source-only adapter: local UTC day boundaries match LocalDailyQuests.
// The original weekly anchor is server-controlled and NOT proven in captures.
// Supply an explicitly documented anchor to a future local-only calendar.
// No native hooks, network, wallet, score or original payout assumptions.
package {
public class LocalRaidCalendar {
    public static const DAY_MS:Number=86400000;
    private static const MAX_DATE_MS:Number=8640000000000000;
    private static function integral(n:Number,lo:Number,hi:Number):Boolean {
        return isFinite(n)&&Math.floor(n)==n&&n>=lo&&n<=hi;
    }
    // anchorDay is an absolute UTC day index, aligned to the first local
    // playable day. Freeze this in versioned persisted configuration.
    // The logical week is relative to that anchor, NOT a live event ID.
    public static function locate(nowMs:Number,anchorDay:Number):Object {
        if(!integral(nowMs,0,MAX_DATE_MS)||!integral(anchorDay,0,100000000))
            throw Error("Invalid local Raid clock");
        return locateAtAnchor(nowMs,anchorDay*DAY_MS);
    }
    // Original quests next reset is server lastResetTime + 86400 seconds,
    // not necessarily UTC midnight. Keep local UTC compatibility above;
    // a future explicitly documented local configuration can pin a full epoch.
    public static function locateAtAnchor(nowMs:Number,anchorMs:Number):Object {
        if(!integral(nowMs,0,MAX_DATE_MS)||!integral(anchorMs,0,MAX_DATE_MS)||nowMs<anchorMs)
            throw Error("Raid calendar not started or invalid epoch");
        var elapsed:Number=Math.floor((nowMs-anchorMs)/DAY_MS);
        var week:int=int(Math.floor(elapsed/7)),day:int=int(elapsed%7);
        var next:Number=anchorMs+(elapsed+1)*DAY_MS;
        return {week:week,day:day,playable:day<6,nextDayMs:next,
            secondsLeft:Math.ceil((next-nowMs)/1000)};
    }
    public static function fresh(nowMs:Number,anchorDay:Number):Object {
        var c:Object=locate(nowMs,anchorDay);
        return LocalRaidProgress.fresh(c.week,c.day);
    }
    // Preserve the frozen pending week/day across the next midnight/reset.
    // Never rewind logical time or accidentally re-enable an old tier.
    public static function observe(state:Object,nowMs:Number,anchorDay:Number):void {
        var c:Object=locate(nowMs,anchorDay);
        LocalRaidProgress.observe(state,c.week,c.day);
    }
    public static function freshAtAnchor(nowMs:Number,anchorMs:Number):Object {
        var c:Object=locateAtAnchor(nowMs,anchorMs);
        return LocalRaidProgress.fresh(c.week,c.day);
    }
    public static function observeAtAnchor(state:Object,nowMs:Number,anchorMs:Number):void {
        var c:Object=locateAtAnchor(nowMs,anchorMs);
        LocalRaidProgress.observe(state,c.week,c.day);
    }
}
}
