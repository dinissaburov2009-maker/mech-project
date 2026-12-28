// Source-only LOCAL estimate. Never represents the original server formula.
// Caller must supply a documented policy, a proved complete terminal and
// native report evidence for every encounter. No currency/rank integration.
package {
public class LocalRaidScoreEstimator {
    private static const MAX:Number=2147483647;
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)==n&&n>=lo&&n<=hi;
    }
    private static function weight(n:*):Boolean {return typeof n==="number"&&isFinite(n)&&n>=0&&n<=10;}
    private static function same(a:Object,b:Object):Boolean {return JSON.stringify(a)===JSON.stringify(b);}
    private static function hpOK(a:*,origin:Array,team:int):Boolean {
        if(!(a is Array)||a.length!==team||!(origin is Array)||origin.length!==team)return false;
        for(var i:int=0;i<team;i++){
            if(!(a[i] is Array)||!(origin[i] is Array)||a[i].length!==2||origin[i].length!==2||
                !integral(a[i][1],1,MAX)||!integral(a[i][0],0,a[i][1])||a[i][1]!==origin[i][1])return false;
        }
        return true;
    }
    private static function unavailable(why:String):Object {return {version:1,kind:"local-estimate",available:false,reason:why,score:null};}
    // policy cap and coefficients are explicitly LOCAL, must not be silently
    // inferred from a missing server table. Higher enemy-action or event
    // penalty remains a hypothesis to calibrate against actual recordings.
    public static function validPolicy(policy:Object):Boolean {
        return policy&&policy.provenance==="local-estimate"&&integral(policy.cap,1,1000000)&&
            weight(policy.ownWeight)&&weight(policy.enemyWeight)&&weight(policy.unknownWeight)&&
            policy.enemyWeight>=policy.ownWeight&&integral(policy.enemyPositiveEntryPenalty,0,policy.cap);
    }
    public static function estimate(plan:Object,terminal:Object,policy:Object):Object {
        if(!validPolicy(policy))return unavailable("Explicit local policy required");
        if(!plan||!(plan.required is Array)||plan.required.length===0||!(plan.team>=1&&plan.team<=3)||!terminal||
            terminal.outcome!=="win"||terminal.mapKey!==plan.key||!integral(terminal.id,1,MAX))
            return unavailable("Full-map victory required");
        var e:Object=terminal.evidence;
        if(!e||e.version!==1||e.id!==terminal.id||e.mapKey!==plan.key||e.team!==plan.team||e.partial!==false||
            !(e.initialClears is Array)||e.initialClears.length!==0||!(e.events is Array)||e.events.length>128||
            !hpOK(e.origin,e.origin,plan.team)||!hpOK(e.current,e.origin,plan.team))return unavailable("Incomplete checkpoint history");
        var hp:Array=e.origin,seen:Array=[],maximum:Number=0,own:Number=0,enemy:Number=0,unknown:Number=0,entries:Number=0;
        for each(var row:Array in hp){maximum+=row[1];unknown+=row[1]-row[0];}
        for each(var ev:Object in e.events){
            if(!ev||["stable","terminal"].indexOf(ev.kind)<0||!same(ev.before,hp)||!hpOK(ev.after,e.origin,plan.team)||
                !(ev.added is Array)||ev.added.length>1||(!ev.added.length&&same(ev.before,ev.after)))
                return unavailable("Invalid checkpoint transition");
            var r:Object=ev.report;
            if(!r||!integral(r.cell,1,MAX)||plan.required.indexOf(r.cell)<0||
                ["youWon","youLost","playerQuit"].indexOf(r.result)<0||
                !LocalRaidBattleReportEvidence.validSummary(r.summary,plan.team)||r.summary.completeActionStream!==true)
                return unavailable("Native report missing or incomplete");
            if(r.result==="youWon"){
                if(ev.added.length!==1||ev.added[0]!==r.cell||seen.indexOf(r.cell)>=0)
                    return unavailable("Unproved hostile group");
                seen.push(r.cell);
            }else if(ev.added.length!==0)return unavailable("Nonwin cannot clear a group");
            entries+=r.summary.opponent.positiveEntries;
            if(plan.team===1){
                var attr:Object=r.summary.hpAttribution;
                if(!attr||attr.start!==ev.before[0][0]||attr.end!==ev.after[0][0])
                    return unavailable("Reported HP disagrees with checkpoint");
                own+=attr.ownActionLoss;enemy+=attr.opponentActionLoss;
            }else{
                // Native team protocol lacks reliable slot IDs across swaps.
                // Measure only observed net per-slot loss, not hit causation.
                for(var i:int=0;i<plan.team;i++)unknown+=Math.max(0,ev.before[i][0]-ev.after[i][0]);
            }
            hp=ev.after;
        }
        if(!same(hp,e.current)||seen.length!==plan.required.length)return unavailable("Missing hostile groups");
        for each(var cell:int in plan.required)if(seen.indexOf(cell)<0)return unavailable("Missing hostile groups");
        var hpPenalty:Number=Math.ceil(policy.cap*(own*policy.ownWeight+enemy*policy.enemyWeight+unknown*policy.unknownWeight)/maximum);
        var hitPenalty:Number=entries*policy.enemyPositiveEntryPenalty;
        var points:int=int(Math.max(1,Math.min(policy.cap,policy.cap-hpPenalty-hitPenalty)));
        return {version:1,kind:"local-estimate",available:true,score:points,cap:policy.cap,
            ownActionLoss:own,opponentActionLoss:enemy,unattributedNetLoss:unknown,reportedOpponentPositiveEntries:entries,
            maxHP:maximum,hpPenalty:hpPenalty,reportedEntryPenalty:hitPenalty,team:plan.team};
    }
}
}
