// Source-only weekly first-clear transaction wrapper.
// No native save, wallet setter, score fabrication, timer or display callback.
// Caller commits state+wallet atomically and ONLY THEN presents receipt.
package {
public class LocalRaidFirstClearEconomy {
    private static const MAX:Number=2147483647;
    private static const GOLD:Array=[3000,5000,7000,9000,10000,12000];
    private static const TOKENS:Array=[2,2,4,4,6,8];
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)===n&&n>=lo&&n<=hi;
    }
    private static function need(ok:Boolean,msg:String):void {if(!ok)throw Error(msg);}
    private static function clone(o:Object):Object {return JSON.parse(JSON.stringify(o));}
    public static function basePreview(tier:*):Object {
        if(!integral(tier,0,5))return null;
        return {gold:GOLD[tier],tokens:TOKENS[tier],provenance:"observed-public-base",claimable:false};
    }
    // Require each configured map's frozen policy to correspond exactly to
    // the same local merit version used by eventual weekly settlement.
    // Unknown maps and missing policies stay locked under WeeklyDraft.
    public static function configured(s:Object,ledgerPolicy:String):Boolean {
        if(ledgerPolicy!==LocalRaidBenchmarkPolicy.POLICY_ID||!LocalRaidWeeklyDraft.valid(s))return false;
        for(var i:int=0;i<6;i++){
            var m:Object=s.rotation.maps[i];
            if(m===null||m.policy===null)continue;
            var expected:Object=LocalRaidBenchmarkPolicy.scorePolicy(i),p:Object=m.policy;
            if(p.id!==expected.id||p.provenance!==expected.provenance||p.cap!==expected.cap||
                p.ownWeight!==expected.ownWeight||p.enemyWeight!==expected.enemyWeight||
                p.unknownWeight!==expected.unknownWeight||
                p.enemyPositiveEntryPenalty!==expected.enemyPositiveEntryPenalty)return false;
        }
        // WeeklyDraft compares semantic score values. Bind own policy tag
        // too, including a persisted attempt, before any payout.
        if(s.attempt&&s.attempt.map.policy.id!==ledgerPolicy)return false;
        return true;
    }
    private static function validWallet(w:Object):Boolean {
        return w&&integral(w.gold,0,MAX)&&integral(w.tokens,0,MAX)&&integral(w.tokens_bonus,0,MAX);
    }
    // ledgerPolicy is an independently persisted trusted version bound at NEW
    // week creation. A caller must not retro-label arbitrary scores or LAB
    // sessions. fullMapProven comes exclusively from the native weekly driver.
    public static function finish(s:Object,wallet:Object,t:Object,terminal:Object,
        fullMapProven:Boolean,ledgerPolicy:String):Object {
        need(configured(s,ledgerPolicy),"Invalid or unbound Raid weekly rotation; preserve save");
        need(validWallet(wallet),"Invalid Raid wallet; preserve save");
        var done:Object=LocalRaidWeeklyDraft.finish(s,t,terminal,fullMapProven);
        if(!done)return null;
        var next:Object=clone(wallet),receipt:Object=null,r:Object=done.result;
        // A replay, loss, unscored win or abort may still settle the attempt,
        // but cannot award first-clear currency.
        if(r.scored===true&&r.ledger.firstClear===true){
            var b:Object=basePreview(r.tier);
            need(b!==null&&next.gold+b.gold<=MAX&&next.tokens+b.tokens<=MAX&&
                next.tokens_bonus+b.tokens<=MAX,"Raid first-clear wallet overflow; preserve save");
            next.gold+=b.gold;next.tokens+=b.tokens;next.tokens_bonus+=b.tokens;
            receipt={kind:"local-first-clear",key:"raid-first-v1:"+r.week+":"+r.tier+":"+r.id,
                policy:ledgerPolicy,week:r.week,tier:r.tier,id:r.id,gold:b.gold,tokens:b.tokens};
        }
        return {state:done.state,wallet:next,result:r,reward:receipt?{gold:receipt.gold,tokens:receipt.tokens}:null,
            receipt:receipt,displayOnly:receipt!==null,network:false};
    }
}
}
