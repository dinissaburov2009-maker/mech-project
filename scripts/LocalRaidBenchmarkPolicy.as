// Explicit offline balance candidate, not an original server ranking or score formula.
// Native caller must independently verify a full weekly attempt (NEVER a LAB practice)
// and bind this policy ID when creating the week ledger. No wallet mutation here.
package {
public class LocalRaidBenchmarkPolicy {
    public static const POLICY_ID:String="raid-local-merit-v1";
    private static const MAX:Number=2147483647;
    // [minimum total, benchmark placement, gold, tokens]
    // Placements are offline merit brackets, not simulated/real player ranks.
    // Upper prize rows are literal public video amounts, lower rows modeled.
    private static const BRACKETS:Array=[
        [27200,1,340000,500],[26900,2,300000,400],[26396,3,260000,300],
        [25644,4,245200,250],[24900,9,212900,250],[23500,36,157650,175],
        [22500,59,138000,150],[21000,80,125850,150],[18000,116,111050,150],
        [15000,250,90000,100],[13000,500,70000,50],[9000,1000,50000,35],
        [6500,1500,35000,25],[3900,2500,22000,20],[1300,5000,10000,10],
        [1,10000,1000,5]
    ];
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)===n&&n>=lo&&n<=hi;
    }
    // Zero-based native tier. 1300*tier is observed for 1-4 and an explicit
    // extrapolation for 5/6. Magnitude weights and positive-entry cost are
    // a local approximation, not the original hidden damage penalty.
    public static function scorePolicy(tier:*):Object {
        if(!integral(tier,0,5))return null;
        return {id:POLICY_ID,provenance:"local-estimate",cap:1300*(tier+1),
            ownWeight:0.69,enemyWeight:1,unknownWeight:1,enemyPositiveEntryPenalty:48};
    }
    public static function estimate(plan:Object,terminal:Object):Object {
        var policy:Object=plan?scorePolicy(plan.tier):null;
        if(!policy)return {version:1,kind:"local-estimate",available:false,
            reason:"Unknown Raid tier",score:null};
        var result:Object=LocalRaidScoreEstimator.estimate(plan,terminal,policy);
        result.policy=POLICY_ID;
        return result;
    }
    // Valid only for best scores from the same policy-versioned weekly ledger.
    // Enforce native sequential tiers and cap per tier independently even for
    // archived ledgers (LocalRaidProgress's archive validation is broader).
    private static function merits(best:*):Object {
        if(!(best is Array)||best.length!==6)return null;
        var total:int=0,tier:int=0,ended:Boolean=false;
        for(var i:int=0;i<6;i++){
            if(!integral(best[i],0,1300*(i+1)))return null;
            if(best[i]===0)ended=true;
            else{
                if(ended)return null;
                total+=best[i];tier=i+1;
            }
        }
        if(!tier)return null;
        for each(var b:Array in BRACKETS){
            if(total>=b[0])return {score:total,tier:tier,rank:b[1],gold:b[2],tokens:b[3]};
        }
        return null;
    }
    public static function preview(p:Object,ledgerPolicy:String):Object {
        if(ledgerPolicy!==POLICY_ID||!LocalRaidProgress.valid(p))return null;
        var r:Object=merits(p.best);
        if(!r)return null;
        r.week=p.week;r.policy=POLICY_ID;r.provenance="local-merit-preview";
        r.final=false;r.rankIsBenchmark=true;r.claimable=false;
        return r;
    }
    // Only the closed week / immutable archive may furnish the final row.
    // Caller must verify ledgerPolicy was durably bound at initialization,
    // not retroactively label a guest profile or unscored practice.
    public static function settlementRow(p:Object,week:*,ledgerPolicy:String):Object {
        if(ledgerPolicy!==POLICY_ID||!integral(week,0,MAX)||!LocalRaidProgress.valid(p))return null;
        var best:Array=null;
        if(p.week===week&&p.day===6&&p.pending===null)best=p.best;
        else for each(var a:Object in p.archive)if(a.week===week)best=a.best;
        var r:Object=merits(best);
        if(!r)return null;
        r.week=week;r.policy=POLICY_ID;r.provenance="local-final-policy";
        r.final=true;r.rankIsBenchmark=true;
        return r;
    }
}
}
