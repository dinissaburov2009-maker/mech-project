// Source-only projection of the native BMScreenBattle report. Do not equate
// reported positive damage entries with the original RAID scoring penalty.
// A report is an observation, not an authority for wins, payments or rank.
package {
public class LocalRaidBattleReportEvidence {
    private static const MAX:Number=2147483647;
    private static const MAX_ROWS:int=4096;
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)==n&&n>=lo&&n<=hi;
    }
    private static function decimal(s:String,lo:Number,hi:Number):Number {
        if(!/^-?(0|[1-9][0-9]*)$/.test(s))throw Error("Invalid native Raid status token");
        var n:Number=Number(s);
        if(!integral(n,lo,hi))throw Error("Out-of-range native Raid status token");
        return n;
    }
    // BMReplayStatus.getProtocolString has exactly 12 numeric values plus
    // "X"; statuses are concatenated without another separator. HP is signed.
    private static function hps(s:*,count:int):Array {
        if(!(s is String)||s.length>MAX_ROWS*160)throw Error("Invalid native Raid status stream");
        var chunks:Array=s.split("X"),out:Array=[];
        if(chunks.length!==count+2||chunks.pop()!=="")throw Error("Native Raid status count mismatch");
        for each(var chunk:String in chunks){
            var row:Array=chunk.split("_");
            if(row.length!==13||row[12]!=="")throw Error("Native Raid status field count");
            for(var i:int=0;i<12;i++){
                var hi:Number=(i===7||i===8)?1:4294967295;
                decimal(row[i],(i===1||i>=9)?-MAX:0,(i===1||i>=9)?MAX:hi);
            }
            out.push(Math.max(0,Number(row[1])));
        }
        return out;
    }
    // Native addBattleReportData appends zero-damage actions as well as
    // actual positive entries, and can report negative healing. Keep both
    // the count and raw sum; don't call the raw sum actual lost HP.
    private static function damage(rows:*,idKey:String):Object {
        if(!(rows is Array)||rows.length>MAX_ROWS)throw Error("Invalid native Raid damage stream");
        var hits:int=0,zeros:int=0,heals:int=0;
        var raw:Number=0,heal:Number=0;
        for each(var r:Object in rows){
            if(!r||typeof r[idKey]!=="number"||!integral(r[idKey],0,MAX)||
                typeof r.damage!=="number"||!isFinite(r.damage)||r.damage< -MAX||r.damage>MAX)
                throw Error("Invalid native Raid reported damage");
            if(r.damage>0){hits++;raw+=r.damage;}
            else if(r.damage<0){heals++;heal-=r.damage;}
            else zeros++;
        }
        return {positiveEntries:hits,rawPositiveDamage:raw,zeroEntries:zeros,negativeEntries:heals,rawHealing:heal};
    }
    private static function damageOK(d:Object):Boolean {
        return d&&integral(d.positiveEntries,0,MAX_ROWS)&&integral(d.zeroEntries,0,MAX_ROWS)&&
            integral(d.negativeEntries,0,MAX_ROWS)&&d.positiveEntries+d.zeroEntries+d.negativeEntries<=MAX_ROWS&&
            typeof d.rawPositiveDamage==="number"&&isFinite(d.rawPositiveDamage)&&d.rawPositiveDamage>=0&&d.rawPositiveDamage<=MAX_ROWS*MAX&&
            typeof d.rawHealing==="number"&&isFinite(d.rawHealing)&&d.rawHealing>=0&&d.rawHealing<=MAX_ROWS*MAX&&
            (d.rawPositiveDamage>0)===(d.positiveEntries>0)&&(d.rawHealing>0)===(d.negativeEntries>0);
    }
    public static function validSummary(r:Object,team:int):Boolean {
        if(!r||r.version!==1||r.team!==team||team<1||team>3||
            !(r.completeActionStream is Boolean)||!damageOK(r.player)||!damageOK(r.opponent))return false;
        if(r.hpAttribution===null)return !r.completeActionStream||team>1;
        if(!r.completeActionStream||team!==1)return false;
        var h:Object=r.hpAttribution;
        return h&&integral(h.start,0,MAX)&&integral(h.end,0,MAX)&&
            integral(h.ownActionLoss,0,MAX_ROWS*MAX)&&integral(h.opponentActionLoss,0,MAX_ROWS*MAX)&&integral(h.gained,0,MAX_ROWS*MAX)&&
            integral(h.ownActionLossEvents,0,MAX_ROWS)&&integral(h.opponentActionLossEvents,0,MAX_ROWS)&&
            h.ownActionLossEvents+h.opponentActionLossEvents<=MAX_ROWS&&
            (h.ownActionLoss>0)===(h.ownActionLossEvents>0)&&(h.opponentActionLoss>0)===(h.opponentActionLossEvents>0)&&
            h.start+h.gained-h.ownActionLoss-h.opponentActionLoss===h.end;
    }
    public static function summarize(report:Object,team:int):Object {
        if(!report||team<1||team>3)throw Error("Invalid native Raid report");
        var player:Object=damage(report.playerDamage,"playerItemID"),opponent:Object=damage(report.opponentDamage,"itemID");
        var out:Object={version:1,team:team,player:player,opponent:opponent,hpAttribution:null,completeActionStream:false};
        // Team status contains only selected mech HP, not its slot; a forced
        // switch can make a simple HP difference false. Do not infer sources.
        // 1v1 action actor is readable but not causation (backfire vs secondary
        // effects). Label the timing only, never assert direct self damage.
        try{
            if(!(report.replay is String)||report.replay.length>MAX_ROWS*100)throw Error("Invalid native Raid replay");
            var actions:Array=report.replay===""?[]:report.replay.split("_");
            if(actions.length>MAX_ROWS)throw Error("Native Raid replay too long");
            var actors:Array=[];
            for each(var action:String in actions){
                var main:String=String(action.split("+")[0]);
                var parts:Array=main.split("-");
                if(parts.length<2||parts.length>3||["1","2"].indexOf(parts[0])<0||
                    ["FW","SH","KI","MV","TP","CH","HR","DA","DD","SA","SD","SW","QU"].indexOf(parts[1])<0)
                    throw Error("Unknown native Raid action");
                var extra:Boolean=["FW","MV","SW"].indexOf(parts[1])>=0;
                if((parts.length===3)!==extra)throw Error("Invalid native Raid action fields");
                if(parts[1]==="FW"&&!/^[STDL][0-9]*$/.test(parts[2]))throw Error("Invalid native Raid weapon action");
                if(parts[1]==="MV"&&!/^[WJ]$/.test(parts[2]))throw Error("Invalid native Raid movement action");
                if(parts[1]==="SW"&&!/^[123]$/.test(parts[2]))throw Error("Invalid native Raid switch action");
                if(team===1&&parts[1]==="SW")throw Error("Ambiguous native 1v1 switch");
                actors.push(Number(parts[0]));
            }
            var playerHP:Array=hps(report.status1,actions.length);
            var opponentHP:Array=hps(report.status2,actions.length);
            out.completeActionStream=true;
            if(team===1){
                var own:Number=0,other:Number=0,gain:Number=0,ownEvents:int=0,otherEvents:int=0;
                for(var i:int=0;i<actors.length;i++){
                    var loss:Number=playerHP[i]-playerHP[i+1];
                    if(loss>0){
                        if(actors[i]===1){own+=loss;ownEvents++;}
                        else{other+=loss;otherEvents++;}
                    }else if(loss<0)gain-=loss;
                }
                out.hpAttribution={start:playerHP[0],end:playerHP[playerHP.length-1],
                    ownActionLoss:own,opponentActionLoss:other,gained:gain,
                    ownActionLossEvents:ownEvents,opponentActionLossEvents:otherEvents};
            }
        }catch(e:Error){out.completeActionStream=false;out.hpAttribution=null;}
        return out;
    }
}
}
