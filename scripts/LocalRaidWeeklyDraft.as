// Staged pure weekly adapter. No native map hook or economy writes.
// Freeze a versioned local rotation; absent evidence never becomes a map,
// practice history never becomes ranked history, and a failed score has
// no reward/best/advance. Caller still owns real native proof and atomic save.
package {
public class LocalRaidWeeklyDraft {
    private static const MAX:Number=2147483647;
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)==n&&n>=lo&&n<=hi;
    }
    private static function copy(a:Object):Object {return JSON.parse(JSON.stringify(a));}
    private static function same(a:Object,b:Object):Boolean {return JSON.stringify(a)===JSON.stringify(b);}
    private static function need(ok:Boolean,msg:String):void {if(!ok)throw Error(msg);}
    private static function mapOK(m:Object,tier:int,approx:Boolean):Boolean {
        if(!m||m.tier!==tier||!(m.key is String)||!m.key.length||m.key.length>128||
            !integral(m.team,1,3)||!(m.required is Array)||!m.required.length||m.required.length>400||
            !(m.provenance==="original-capture"||(approx&&m.provenance==="local-approx")))return false;
        var seen:Array=[];
        for each(var cell:* in m.required){
            if(!integral(cell,1,400)||seen.indexOf(cell)>=0)return false;
            seen.push(cell);
        }
        // Unknown score policy permits inspection, not a scored reservation.
        return m.policy===null||LocalRaidScoreEstimator.validPolicy(m.policy);
    }
    public static function validRotation(r:Object):Boolean {
        if(!r||r.version!==1||!(r.id is String)||!r.id.length||r.id.length>128||
            !(r.allowApproximate is Boolean)||!(r.maps is Array)||r.maps.length!==6)return false;
        var keys:Array=[];
        for(var i:int=0;i<6;i++){
            var m:Object=r.maps[i];
            if(m===null)continue;
            if(!mapOK(m,i,r.allowApproximate)||keys.indexOf(m.key)>=0)return false;
            keys.push(m.key);
        }
        return true;
    }
    public static function fresh(nowMs:Number,anchorMs:Number,rotation:Object):Object {
        need(validRotation(rotation),"Invalid local Raid rotation");
        return {version:1,anchorMs:anchorMs,rotation:copy(rotation),
            progress:LocalRaidCalendar.freshAtAnchor(nowMs,anchorMs),attempt:null,last:null};
    }
    private static function match(a:Object,b:Object):Boolean {
        return a&&b&&a.id===b.id&&a.week===b.week&&a.day===b.day&&a.tier===b.tier&&a.mapKey===b.mapKey;
    }
    // AMF may reorder object properties after reload; compare semantic
    // policy/map fields, not JSON object serialization order.
    private static function sameMap(a:Object,b:Object):Boolean {
        if(!a||!b||a.key!==b.key||a.tier!==b.tier||a.team!==b.team||
            a.provenance!==b.provenance||!same(a.required,b.required))return false;
        var x:Object=a.policy,y:Object=b.policy;
        if(!x||!y)return x===y;
        return x.provenance===y.provenance&&x.cap===y.cap&&x.ownWeight===y.ownWeight&&
            x.enemyWeight===y.enemyWeight&&x.unknownWeight===y.unknownWeight&&
            x.enemyPositiveEntryPenalty===y.enemyPositiveEntryPenalty;
    }
    public static function valid(s:Object):Boolean {
        if(!s||s.version!==1||!integral(s.anchorMs,0,8640000000000000)||!validRotation(s.rotation)||
            !LocalRaidProgress.valid(s.progress)||!s.hasOwnProperty("attempt")||!s.hasOwnProperty("last"))return false;
        var last:Object=s.last;
        if(last===null){if(s.progress.lastSettled!==0)return false;}
        else if(!last||last.id!==s.progress.lastSettled||!integral(last.week,0,MAX)||!integral(last.day,0,5)||
            !integral(last.tier,0,5)||!(last.mapKey is String)||["win","loss","abort"].indexOf(last.outcome)<0||
            !(last.scored is Boolean)||(last.scored?(last.outcome!=="win"||!integral(last.score,1,1000000)):last.score!==null))return false;
        var pending:Object=s.progress.pending;
        if(!pending)return s.attempt===null;
        var m:Object=s.rotation.maps[pending.tier];
        return s.attempt&&match(s.attempt.ticket,pending)&&m&&m.key===pending.mapKey&&m.policy!==null&&
            mapOK(s.attempt.map,pending.tier,s.rotation.allowApproximate)&&sameMap(s.attempt.map,m);
    }
    // Return a new state only; caller atomically persists with map checkpoint.
    public static function observe(s:Object,nowMs:Number):Object {
        need(valid(s),"Invalid saved local Raid week");
        var n:Object=copy(s);LocalRaidCalendar.observeAtAnchor(n.progress,nowMs,n.anchorMs);
        need(valid(n),"Invalid observed Raid week");return n;
    }
    public static function reserve(s:Object,nowMs:Number):Object {
        var n:Object=observe(s,nowMs);
        if(!LocalRaidProgress.canStart(n.progress))return {state:n,ticket:null,why:"No playable day or pending attempt"};
        var m:Object=n.rotation.maps[n.progress.tier];
        if(!m)return {state:n,ticket:null,why:"Original or approved local map unavailable"};
        if(!m.policy)return {state:n,ticket:null,why:"Explicit local score policy unavailable"};
        var t:Object=LocalRaidProgress.reserve(n.progress,m.key);
        need(t!=null,"Raid reservation failed");
        n.attempt={ticket:copy(t),map:copy(m)};
        need(valid(n),"Invalid staged Raid reservation");
        return {state:n,ticket:copy(t),map:copy(m),rotationId:n.rotation.id};
    }
    // Native driver must independently prove all required map cells (or a
    // loss/abort) and pass a same-ticket terminal. Never consume a practice
    // record as a ranked result just because its map key happens to match.
    public static function finish(s:Object,t:Object,terminal:Object,fullMapProven:Boolean):Object {
        need(valid(s),"Invalid saved local Raid week");
        if(!s.attempt||!match(s.attempt.ticket,t)||!terminal||terminal.id!==t.id||
            terminal.mapKey!==t.mapKey||terminal.scope!=="weekly-local"||terminal.rotationId!==s.rotation.id||
            terminal.week!==t.week||terminal.day!==t.day||terminal.tier!==t.tier||["win","loss","abort"].indexOf(terminal.outcome)<0)return null;
        if(terminal.outcome==="win"&&!fullMapProven)return null;
        var n:Object=copy(s),m:Object=n.attempt.map,estimate:Object=null;
        if(terminal.outcome==="win")estimate=LocalRaidScoreEstimator.estimate(m,terminal,m.policy);
        var scored:Boolean=estimate!=null&&estimate.available===true;
        var result:Object=LocalRaidProgress.finish(n.progress,t,scored,scored?estimate.score:0,scored&&fullMapProven);
        need(result!=null,"Raid terminal collision");
        // Preserve observed outcome, distinguish it from accepted scored win.
        // Unscored native win settles the attempt without unlocking or award.
        n.last={id:t.id,week:t.week,day:t.day,tier:t.tier,mapKey:t.mapKey,
            outcome:terminal.outcome,scored:scored,score:scored?estimate.score:null,
            reason:estimate&&!scored?estimate.reason:null,estimate:estimate,ledger:result};
        n.attempt=null;
        need(valid(n),"Invalid staged Raid settlement");
        return {state:n,result:copy(n.last)};
    }
}
}
