// Source-only weekly settlement transaction contract. No native registration,
// wallet setter, persistence, network, or original server rank formula.
// A trusted local rank provider must issue a FINAL row, not a prize preview.
// The caller atomically saves both returned ledger AND wallet before a
// display-only native reward animation; a failed write retains the old pair.
package {
public class LocalRaidSettlementDraft {
    private static const MAX:Number=2147483647;
    private static const LIMIT:int=64;
    private static const BUCKETS:Array=[3,10,50,100,500,1000];
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)===n&&n>=lo&&n<=hi;
    }
    private static function need(ok:Boolean,msg:String):void {if(!ok)throw Error(msg);}
    private static function clone(o:Object):Object {return JSON.parse(JSON.stringify(o));}
    public static function fresh():Object {return {version:1,lastFinalized:-1,entries:[]};}
    private static function key(e:Object):String {
        return "raid-final-v1:"+e.week+":"+e.policy+":"+e.score+":"+e.tier+":"+e.rank+":"+e.gold+":"+e.tokens;
    }
    public static function valid(s:Object):Boolean {
        if(!s||s.version!==1||!integral(s.lastFinalized,-1,MAX)||!(s.entries is Array)||s.entries.length>LIMIT)return false;
        var last:int=-1;
        for each(var e:Object in s.entries){
            if(!e||!integral(e.week,0,MAX)||e.week<=last||!integral(e.score,1,6000000)||
                !integral(e.tier,1,6)||!integral(e.rank,1,MAX)||!integral(e.gold,0,MAX)||
                !integral(e.tokens,0,MAX)||e.gold+e.tokens<=0||!(e.policy is String)||
                !/^[a-zA-Z0-9._-]{1,48}$/.test(e.policy)||e.provenance!=="local-final-policy"||
                e.key!==key(e)||!(e.claimed is Boolean))return false;
            last=e.week;
        }
        return s.entries.length===0?s.lastFinalized===-1:last===s.lastFinalized;
    }
    private static function require(s:Object):void {need(valid(s),"Invalid Raid settlement; preserve save");}
    public static function badge(rank:int,tier:int):Object {
        need(integral(rank,1,MAX)&&integral(tier,1,6),"Invalid Raid placement");
        for each(var bound:int in BUCKETS)if(rank<=bound)return {kind:"top",value:bound};
        return {kind:"tier",value:tier};
    }
    // Finalize only a closed logical week and an independently settled row.
    // The rank is never taken from a scrolling/current leaderboard, nor from
    // an interpolated preview. An archive can recover an offline missed break.
    // No implicit reward for empty weeks; no extrapolation across missing weeks.
    public static function freeze(s:Object,p:Object,row:Object):Object {
        require(s);need(LocalRaidProgress.valid(p),"Invalid Raid progress");
        need(row&&row.provenance==="local-final-policy"&&row.final===true&&
            integral(row.week,0,MAX)&&integral(row.score,1,6000000)&&integral(row.tier,1,6)&&
            integral(row.rank,1,MAX)&&integral(row.gold,0,MAX)&&integral(row.tokens,0,MAX)&&
            row.gold+row.tokens>0&&row.policy is String&&/^[a-zA-Z0-9._-]{1,48}$/.test(row.policy),
            "Final local placement required");
        var best:Array=null;
        if(p.week===row.week&&p.day===6&&!p.pending)best=p.best;
        else for each(var a:Object in p.archive)if(a.week===row.week)best=a.best;
        need(best!==null,"Raid has not settled");
        var total:int=0,tier:int=0;
        for(var i:int=0;i<best.length;i++){total+=best[i];if(best[i]>0)tier=i+1;}
        need(total===row.score&&tier===row.tier,"Final placement does not match frozen score");
        var next:Object=clone(s),e:Object=null;
        // A later leaderboard rank/tie change cannot reprice an existing award.
        for each(e in next.entries)if(e.week===row.week)return next;
        // A compacted claimed week remains non-replayable forever via the
        // monotonic finalized watermark. Never remove an unclaimed award.
        need(row.week>next.lastFinalized,"Old finalized Raid week");
        while(next.entries.length>=LIMIT&&next.entries[0].claimed===true)next.entries.shift();
        need(next.entries.length<LIMIT,"Unclaimed Raid settlement backlog; preserve it");
        e={week:row.week,score:row.score,tier:row.tier,rank:row.rank,gold:row.gold,tokens:row.tokens,
            policy:row.policy,provenance:"local-final-policy",claimed:false};
        e.key=key(e);next.entries.push(e);next.lastFinalized=e.week;require(next);return next;
    }
    public static function pending(s:Object):Object {
        require(s);
        for each(var e:Object in s.entries)if(!e.claimed){
            var p:Object=clone(e);p.badge=badge(e.rank,e.tier);return p;
        }
        return null;
    }
    // Pure transaction proposal; no mutation to previous ledger or wallet.
    // Repeated clicks/stale key return null. Do not animate before commit.
    public static function claim(s:Object,wallet:Object,expectedKey:String):Object {
        require(s);
        var p:Object=pending(s);
        if(!p||p.key!==expectedKey)return null;
        need(wallet&&integral(wallet.gold,0,MAX)&&integral(wallet.tokens,0,MAX)&&
            integral(wallet.tokens_bonus,0,MAX)&&wallet.gold+p.gold<=MAX&&wallet.tokens+p.tokens<=MAX&&
            wallet.tokens_bonus+p.tokens<=MAX,"Invalid Raid wallet or overflow");
        var next:Object=clone(s),w:Object=clone(wallet);
        for each(var e:Object in next.entries)if(e.key===expectedKey)e.claimed=true;
        w.gold+=p.gold;w.tokens+=p.tokens;w.tokens_bonus+=p.tokens;
        require(next);
        return {state:next,wallet:w,reward:{gold:p.gold,tokens:p.tokens},receipt:p,
            displayOnly:true,network:false};
    }
}
}
