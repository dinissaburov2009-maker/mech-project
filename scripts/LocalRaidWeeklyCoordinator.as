// Disabled pure weekly-local coordinator. Separate from mechLocalRaidMapPractice.
// Native owner builds trusted plans and typed snapshots, and commits session,
// settlement and (when changed) wallet in ONE synchronous SharedObject flush.
// No native save, inventory, profile, calendar clock, UI or reward callback.
package {
public class LocalRaidWeeklyCoordinator {
    public static const SCOPE:String="weekly-local";
    public static const SESSION_KEY:String="mechLocalRaidWeeklyV1";
    private static const MAX:Number=2147483647;
    private static const MISSION_BASE:Number=1000000000;
    private static const MAX_ATTEMPT:Number=1000000000;
    private static const IDS:Array=[468,1900001021,1900001031,467,1900001051,1900001061];
    private static const VISUAL:Array=[null,"visual-v1:1900001021:c916f584","visual-v1:1900001031:f847709d",null,
        "visual-v1:1900001051:f8ee49f9","visual-v1:1900001061:29dbec22"];
    private static const SCALE:Array=[1,1.5,1.5,1,2,2];
    private static const TEAM:Array=[1,1,1,2,1,1];
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)===n&&n>=lo&&n<=hi;
    }
    private static function need(ok:Boolean,msg:String):void {if(!ok)throw Error(msg);}
    private static function copy(x:Object):Object {return JSON.parse(JSON.stringify(x));}
    // Plain JSON data only. Preserve semantic order of arrays; sort object
    // keys because AMF may reorder properties on cold reload.
    private static function canonical(x:*):String {
        if(x===null||typeof x!=="object")return JSON.stringify(x);
        var out:Array=[];
        if(x is Array){
            for each(var a:* in x)out.push(canonical(a));
            return "["+out.join(",")+"]";
        }
        var keys:Array=[];
        for(var k:String in x)keys.push(k);
        keys.sort();
        for each(k in keys)out.push(JSON.stringify(k)+":"+canonical(x[k]));
        return "{"+out.join(",")+"}";
    }
    private static function same(a:*,b:*):Boolean {return canonical(a)===canonical(b);}
    // Each entry MUST come from freshly rebuilt LocalRaidMapPlan.build
    // (exact captures #468/#467) or OfflineRaidVisualCandidates.review.
    // Fixed six-tier review rotation, NOT asserted original week rotation.
    // Roster shape includes exact native row order/IDs/colors without
    // persisting a second arbitrary roster or accepting network/save plans.
    public static function rotation(entries:Array):Object {
        need(entries is Array&&entries.length===6,"Six trusted Raid plans required");
        var maps:Array=[];
        for(var i:int=0;i<6;i++){
            var entry:Object=entries[i],p:Object=entry?entry.plan:null;
            need(p&&p.tier===i&&p.raidID===IDS[i]&&entry.multiplier===SCALE[i]&&
                p.team===TEAM[i]&&integral(p.theme,1,32)&&integral(p.rows,1,20)&&integral(p.columns,1,20)&&
                integral(p.start,1,p.rows*p.columns)&&p.layout is String&&p.layout.length>0&&
                p.key is String&&p.key.length>0&&p.key.length<=128&&p.required is Array&&p.required.length>0&&p.tiles,
                "Unknown Raid plan");
            var visual:Boolean=VISUAL[i]!==null;
            need(visual?(p.key===VISUAL[i]&&p.captureEquivalent===false&&p.nativeShapeKey is String):
                (p.captureEquivalent!==false&&p.key===p.raidID+":"+i+":"+p.team+":"+p.theme+":"+p.layout),
                "Foreign Raid plan revision");
            var shape:Array=[],seen:Array=[];
            for each(var cell:* in p.required){
                need(integral(cell,1,p.rows*p.columns)&&seen.indexOf(cell)<0,"Invalid Raid encounter cell");
                seen.push(cell);
                var tile:Object=p.tiles[cell];
                need(tile&&tile.position===cell&&tile.code is String&&tile.type is String&&tile.members is Array&&tile.members.length===p.team,
                    "Invalid Raid native encounter");
                var members:Array=[];
                for each(var member:Array in tile.members){
                    need(member is Array&&member.length>0,"Empty Raid roster");
                    var parts:Array=[];
                    for each(var item:Object in member){
                        need(item&&item.slot is String&&integral(item.item,1,65535)&&integral(item.original,1,65535)&&integral(item.color,0,255),
                            "Invalid Raid native item");
                        parts.push([item.slot,item.item,item.original,item.color]);
                    }
                    members.push(parts);
                }
                shape.push([cell,tile.code,tile.type,members]);
            }
            maps.push({tier:i,key:p.key,team:p.team,required:copy(p.required),provenance:visual?"local-approx":"original-capture",
                policy:LocalRaidBenchmarkPolicy.scorePolicy(i),raidID:p.raidID,theme:p.theme,rows:p.rows,columns:p.columns,start:p.start,
                layout:p.layout,nativeShapeKey:visual?p.nativeShapeKey:p.key,multiplier:SCALE[i],shape:canonical(shape)});
        }
        var r:Object={version:1,id:"raid-six-tier-local-v1",allowApproximate:true,maps:maps};
        need(LocalRaidWeeklyDraft.validRotation(r),"Invalid local Raid rotation");
        return r;
    }
    private static function nativeTicket(t:Object,r:Object):Object {
        need(t&&integral(t.id,1,MAX_ATTEMPT),"Raid weekly attempt ID exhausted");
        return {id:t.id,week:t.week,day:t.day,tier:t.tier,mapKey:t.mapKey,missionID:MISSION_BASE+t.id,
            scope:SCOPE,rotationId:r.id};
    }
    private static function ticketMatch(a:Object,b:Object):Boolean {
        return a&&b&&a.id===b.id&&a.week===b.week&&a.day===b.day&&a.tier===b.tier&&a.mapKey===b.mapKey&&
            a.missionID===b.missionID&&a.scope===SCOPE&&b.scope===SCOPE&&a.rotationId===b.rotationId;
    }
    private static function hp(stats:Array,team:int):Array {
        if(!(stats is Array)||stats.length!==team)return null;
        var rows:Array=[];
        for each(var row:Object in stats){
            if(!row||!integral(row.hpMax,1,MAX)||!integral(row.hp,-MAX,row.hpMax))return null;
            rows.push([Math.max(0,row.hp),row.hpMax]);
        }
        return rows;
    }
    private static function complete(e:Object):Boolean {return e&&e.partial===false;}
    private static function checkpointOK(s:Object,t:Object,m:Object):Boolean {
        if(!s||s.version!==1||!ticketMatch(s.ticket,t)||s.raidID!==m.raidID||s.team!==m.team||
            !(s.equipment is String)||s.equipment.length===0||s.equipment.length>16384||
            !integral(s.position,1,m.rows*m.columns)||!integral(s.activeMech,1,m.team)||
            !(s.progress is Array)||!(s.damaged is Array)||!(s.startPairs is Array)||
            !hp(s.stats,m.team)||s.stats[s.activeMech-1].hp<=0)return false;
        // Exact full native row/geometry validation is still required via
        // LocalRaidResumeDraft.snapshot/restore/incompatible in the owner.
        var e:Object=s.evidence;
        if(!e)return true; // Missing journal is explicitly UNSCORED.
        return e.version===1&&e.id===t.id&&e.mapKey===t.mapKey&&e.team===m.team&&e.partial is Boolean&&
            e.events is Array&&e.events.length<=128&&e.initialClears is Array&&e.origin is Array&&
            same(e.current,hp(s.stats,m.team));
    }
    private static function freshCheckpoint(s:Object,t:Object,m:Object):Boolean {
        if(!checkpointOK(s,t,m)||s.position!==m.start||s.progress.length!==0||s.damaged.length!==0||s.startPairs.length!==0)return false;
        var e:Object=s.evidence;
        return complete(e)&&e.events.length===0&&e.initialClears.length===0&&same(e.origin,e.current);
    }
    private static function prefix(old:Object,next:Object,terminal:Boolean):Boolean {
        if(!complete(next))return true; // Invalid/missing history never becomes scored.
        if(!complete(old)||!same(old.origin,next.origin)||!same(old.initialClears,next.initialClears)||
            !(old.events is Array)||!(next.events is Array)||next.events.length<old.events.length||
            next.events.length>old.events.length+1)return false;
        for(var i:int=0;i<old.events.length;i++)if(!same(old.events[i],next.events[i]))return false;
        if(next.events.length===old.events.length)return same(old.current,next.current);
        var e:Object=next.events[next.events.length-1];
        return e&&(terminal?e.kind==="terminal":e.kind==="stable")&&same(e.before,old.current)&&same(e.after,next.current);
    }
    public static function fresh(now:Number,anchor:Number,trusted:Object):Object {
        need(LocalRaidWeeklyDraft.validRotation(trusted),"Trusted rotation required");
        var s:Object={version:1,policy:LocalRaidBenchmarkPolicy.POLICY_ID,revision:0,
            weekly:LocalRaidWeeklyDraft.fresh(now,anchor,trusted),checkpoint:null};
        need(valid(s,trusted),"Invalid initial weekly Raid state");
        return s;
    }
    public static function valid(s:Object,trusted:Object):Boolean {
        if(!s||s.version!==1||s.policy!==LocalRaidBenchmarkPolicy.POLICY_ID||!integral(s.revision,0,MAX-1)||
            !LocalRaidFirstClearEconomy.configured(s.weekly,s.policy)||!trusted||
            !same(s.weekly.rotation,trusted))return false;
        var t:Object=s.weekly.progress.pending;
        if(!t)return s.checkpoint===null;
        if(!integral(t.id,1,MAX_ATTEMPT))return false;
        return same(s.weekly.attempt.map,trusted.maps[t.tier])&&checkpointOK(s.checkpoint,nativeTicket(t,trusted),trusted.maps[t.tier]);
    }
    // Must run BEFORE advancing a calendar or finishing a pending battle
    // across rollover: WeeklyDraft's archive retains at most four weeks.
    private static function freezeAvailable(s:Object,ledger:Object):Object {
        var p:Object=s.weekly.progress,next:Object=ledger;
        for each(var a:Object in p.archive){
            if(a.week<=next.lastFinalized||a.total===0)continue;
            var archived:Object=LocalRaidBenchmarkPolicy.settlementRow(p,a.week,s.policy);
            need(archived!==null,"Invalid archived Raid score; preserve ledger");
            next=LocalRaidSettlementDraft.freeze(next,p,archived);
        }
        if(p.day===6&&!p.pending&&p.week>next.lastFinalized&&LocalRaidProgress.total(p)>0){
            var row:Object=LocalRaidBenchmarkPolicy.settlementRow(p,p.week,s.policy);
            need(row!==null,"Invalid closed Raid score; preserve ledger");
            next=LocalRaidSettlementDraft.freeze(next,p,row);
        }
        return next;
    }
    private static function pair(s:Object,settlement:Object,trusted:Object,now:Number):Object {
        need(valid(s,trusted)&&LocalRaidSettlementDraft.valid(settlement),"Invalid weekly Raid save; preserve it");
        var next:Object=copy(s),ledger:Object=freezeAvailable(next,copy(settlement));
        next.weekly=LocalRaidWeeklyDraft.observe(next.weekly,now);
        ledger=freezeAvailable(next,ledger);
        return {session:next,settlement:ledger};
    }
    private static function walletShape(w:Object):Boolean {
        return w&&integral(w.gold,0,MAX)&&integral(w.tokens,0,MAX)&&integral(w.tokens_bonus,0,w.tokens);
    }
    // Proposal carries same-call stale guards. Native owner checks against
    // current raw root (not live campaign-overwritten profile), then flushes
    // session + settlement + optional wallet together exactly once.
    private static function proposal(s:Object,ledger:Object,next:Object,wallet:Object=null):Object {
        need(s.revision<MAX-1,"Weekly Raid revision exhausted");
        next.session.revision=s.revision+1;
        next.expectedRevision=s.revision;
        next.expectedSession=canonical(s);next.expectedSettlement=canonical(ledger);
        next.expectedWallet=wallet?canonical([wallet.gold,wallet.tokens,wallet.tokens_bonus]):null;
        return next;
    }
    public static function matchesBase(s:Object,ledger:Object,wallet:Object,tx:Object):Boolean {
        return s&&tx&&tx.expectedRevision===s.revision&&tx.expectedSession===canonical(s)&&
            tx.expectedSettlement===canonical(ledger)&&(tx.expectedWallet===null||
            (walletShape(wallet)&&tx.expectedWallet===canonical([wallet.gold,wallet.tokens,wallet.tokens_bonus])));
    }
    public static function observe(s:Object,ledger:Object,trusted:Object,now:Number):Object {
        return proposal(s,ledger,pair(s,ledger,trusted,now));
    }
    // Phase 1: stage a ticket in memory; no persistent pending without its
    // fresh native map snapshot. Caller binds a new typed mission and builds
    // LocalRaidResumeDraft.snapshot plus fresh evidence, then calls reserve.
    public static function prepareReserve(s:Object,ledger:Object,trusted:Object,now:Number):Object {
        var q:Object=pair(s,ledger,trusted,now);
        var a:Object=LocalRaidWeeklyDraft.reserve(q.session.weekly,now);
        if(!a.ticket)return {ticket:null,why:a.why};
        if(!integral(a.ticket.id,1,MAX_ATTEMPT))return {ticket:null,why:"Weekly Raid attempt ID exhausted"};
        return {ticket:nativeTicket(a.ticket,trusted),map:copy(a.map)};
    }
    public static function reserve(s:Object,ledger:Object,trusted:Object,now:Number,snapshot:Object):Object {
        var q:Object=pair(s,ledger,trusted,now),a:Object=LocalRaidWeeklyDraft.reserve(q.session.weekly,now);
        if(!a.ticket||!integral(a.ticket.id,1,MAX_ATTEMPT))return null;
        var t:Object=nativeTicket(a.ticket,trusted);
        if(!freshCheckpoint(snapshot,t,trusted.maps[t.tier]))return null;
        q.session.weekly=a.state;q.session.checkpoint=copy(snapshot);q.ticket=t;
        need(valid(q.session,trusted),"Inconsistent Raid reservation");
        return proposal(s,ledger,q);
    }
    // Stable native checkpoint only; MapSession already proves battle row
    // ordering and generates native journal. Never accept a practice ticket
    // or move a checkpoint backwards across a cleared hostile.
    public static function checkpoint(s:Object,ledger:Object,trusted:Object,now:Number,snapshot:Object):Object {
        var q:Object=pair(s,ledger,trusted,now),p:Object=q.session.weekly.progress.pending;
        if(!p)return null;
        var t:Object=nativeTicket(p,trusted),old:Object=q.session.checkpoint;
        if(!checkpointOK(snapshot,t,trusted.maps[t.tier])||snapshot.equipment!==old.equipment||
            !prefix(old.evidence,snapshot.evidence,false))return null;
        for each(var cell:* in old.progress)if(snapshot.progress.indexOf(cell)<0)return null;
        q.session.checkpoint=copy(snapshot);
        need(valid(q.session,trusted),"Invalid stable Raid checkpoint");
        return proposal(s,ledger,q);
    }
    public static function resume(s:Object,trusted:Object,equipment:String):Object {
        need(valid(s,trusted),"Invalid weekly Raid save; preserve it");
        if(!s.checkpoint)return null;
        if(s.checkpoint.equipment!==equipment)return {incompatible:true,ticket:copy(s.checkpoint.ticket),revision:s.revision};
        // Actual native owner calls LocalRaidResumeDraft.restore with rebuilt
        // full plan and current equipment before binding the live mission.
        return {incompatible:false,checkpoint:copy(s.checkpoint),ticket:copy(s.checkpoint.ticket)};
    }
    // Phase 2 terminal: verify exact weekly scope/ticket and real native
    // completion (not a caller's bare 'win' boolean). Only the native owner
    // constructs this terminal from its actual journal and real map state.
    public static function finish(s:Object,ledger:Object,wallet:Object,trusted:Object,now:Number,
        terminal:Object,profile:Object,nativeTotal:int,nativeRemaining:int):Object {
        need(walletShape(wallet),"Invalid Raid wallet");
        var q:Object=pair(s,ledger,trusted,now),p:Object=q.session.weekly.progress.pending;
        if(!p)return null;
        var t:Object=nativeTicket(p,trusted),m:Object=trusted.maps[t.tier],old:Object=q.session.checkpoint;
        if(!ticketMatch(terminal,t)||["win","abort","loss"].indexOf(terminal.outcome)<0)return null;
        var won:Boolean=terminal.outcome==="win";
        if(won&&(!LocalRaidMapPlan.proof(m,t,profile,nativeTotal,nativeRemaining)||
            !prefix(old.evidence,terminal.evidence,true)))return null;
        if(won&&complete(terminal.evidence)&&!same(terminal.evidence.current,hp(profile.mission_mechStats,m.team)))return null;
        var done:Object=LocalRaidFirstClearEconomy.finish(q.session.weekly,wallet,p,terminal,won,q.session.policy);
        if(!done)return null;
        q.session.weekly=done.state;q.session.checkpoint=null;
        q.settlement=freezeAvailable(q.session,q.settlement);
        q.wallet=done.wallet;q.result=done.result;q.reward=done.reward;q.receipt=done.receipt;
        q.displayOnly=done.displayOnly;q.network=false;
        need(valid(q.session,trusted),"Invalid Raid terminal pair");
        return proposal(s,ledger,q,wallet);
    }
    // Native owner independently calls LocalRaidResumeDraft.incompatible,
    // prompts confirmation for exact revision/ticket, then uses this abort.
    // Unknown/corrupt, mismatched/stale proof or unchanged equipment stays.
    public static function discardIncompatible(s:Object,ledger:Object,wallet:Object,trusted:Object,now:Number,
        ticket:Object,revision:Number,equipment:String,confirmed:Boolean,nativeValidated:Boolean):Object {
        if(!confirmed||!nativeValidated||!valid(s,trusted)||!s.checkpoint||revision!==s.revision||
            !ticketMatch(ticket,s.checkpoint.ticket)||!equipment||equipment===s.checkpoint.equipment)return null;
        var terminal:Object=copy(ticket);terminal.outcome="abort";terminal.evidence=null;
        return finish(s,ledger,wallet,trusted,now,terminal,null,0,0);
    }
}
}
