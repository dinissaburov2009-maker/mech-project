// Run actual pure AS source methods via lightweight source translation.
// Older public fixture tests flow invariants, not current prize formula.
const fs=require('fs'),assert=require('assert'),vm=require('vm'),path=require('path');
const root=path.resolve(__dirname,'..');
function trans(file,cls,names,env={}){
 let s=fs.readFileSync(file,'utf8').replace(new RegExp('package\\s*\\{\\s*public\\s+class\\s+'+cls+'\\s*\\{'),'').replace(/\}\s*\}\s*$/,'');
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,'const $1')
 .replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)')
 .replace(/for each\((\w+) in ([^)]+)\)/g,'for ($1 of $2)')
 .replace(/catch\((\w+):Error\)/g,'catch($1)')
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object)=/g,',$1=')
 .replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")')
 .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/\bint\(/g,'Math.trunc(');
 return vm.runInNewContext(s+'\n({'+names.join(',')+'})',env);
}
const F=name=>path.join(root,"scripts",name+".as");
const progress=trans(F("LocalRaidProgress"),"LocalRaidProgress",["fresh","valid","reserve","finish","observe","total"]);
const evidence=trans(F("LocalRaidBattleReportEvidence"),"LocalRaidBattleReportEvidence",["validSummary","summarize"]);
const estimator=trans(F("LocalRaidScoreEstimator"),"LocalRaidScoreEstimator",["estimate","validPolicy"],{LocalRaidBattleReportEvidence:evidence});
const settlement=trans(F("LocalRaidSettlementDraft"),"LocalRaidSettlementDraft",["fresh","valid","freeze","pending","claim"],{LocalRaidProgress:progress});
const api=trans(F("LocalRaidBenchmarkPolicy"),"LocalRaidBenchmarkPolicy",["scorePolicy","estimate","preview","settlementRow"],{LocalRaidScoreEstimator:estimator,LocalRaidProgress:progress});
const fixture=JSON.parse(fs.readFileSync(path.join(root,"data/raid_local_benchmark_policy_v1.json"),"utf8"));
const publicPrice=JSON.parse(fs.readFileSync(path.join(root,"data/raid_public_replay_leaderboard_observations.json"),"utf8"));
const historic=JSON.parse(fs.readFileSync(path.join(root,"data/raid_weekly_settlement_public_2018.json"),"utf8"));
const P=fixture.id;
let n=0;function eq(a,b){n++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
const copy=x=>JSON.parse(JSON.stringify(x));
function winOne(p,score=1300){
 const t=progress.reserve(p,"full-map-test");
 ok(t);ok(progress.finish(p,t,true,score,true));
}
const close=p=>progress.observe(p,p.week,6);
function freezeCurrent(state,p){
 const row=api.settlementRow(p,p.week,P);ok(row);
 const stateBefore=JSON.stringify(state),pBefore=JSON.stringify(p);
 const next=settlement.freeze(state,p,row);
 eq(JSON.stringify(state),stateBefore);eq(JSON.stringify(p),pBefore);
 ok(settlement.valid(next));return next;
}
function claimFirst(state,wallet){
 const pending=settlement.pending(state);ok(pending);
 const oldState=JSON.stringify(state),oldWallet=JSON.stringify(wallet);
 const tx=settlement.claim(state,wallet,pending.key);ok(tx);
 eq(JSON.stringify(state),oldState);eq(JSON.stringify(wallet),oldWallet);
 eq(tx.wallet.gold,wallet.gold+pending.gold);
 eq(tx.wallet.tokens,wallet.tokens+pending.tokens);
 eq(tx.wallet.tokens_bonus,wallet.tokens_bonus+pending.tokens);
 eq(tx.displayOnly,true);eq(tx.network,false);
 eq(settlement.claim(copy(tx.state),copy(tx.wallet),pending.key),null);
 return [copy(tx.state),copy(tx.wallet),pending.key];
}
// Repeated real logical week progression and cold serialization. Archive
// retains only four weeks but every prior closed week freezes before advance,
// so unsettled rewards are independent of old progress archive rows.
let p=progress.fresh(0,0),s=settlement.fresh(),wallet={gold:0,tokens:0,tokens_bonus:0,inventory:["do-not-change"]},keys=[];
for(let week=0;week<140;week++){
 eq(p.week,week);winOne(p);close(p);s=freezeCurrent(s,p);
 const old=settlement.pending(s);
 eq(old.week,week);eq(old.gold,10000);eq(old.tokens,10);
 let key;[s,wallet,key]=claimFirst(s,wallet);keys.push(key);
 eq(s.lastFinalized,week);ok(s.entries.length<=64);
 eq(settlement.pending(s),null);
 progress.observe(p,week+1,0);p=copy(p);ok(progress.valid(p));
}
eq(wallet,{gold:1400000,tokens:1400,tokens_bonus:1400,inventory:["do-not-change"]});
eq(s.entries.length,64);eq(s.entries[0].week,76);ok(s.entries.every(x=>x.claimed));
eq(p.archive.length,4);eq(s.lastFinalized,139);
for(const key of keys)eq(settlement.claim(s,wallet,key),null);
// Return an old week with independently reconstructed valid closed progress;
// finalized watermark prevents evicted old ledger claims forever.
let old=progress.fresh(0,0);winOne(old);close(old);
bad(()=>settlement.freeze(s,old,api.settlementRow(old,0,P)));
// 64 unclaimed weeks: do not silently drop prizes or reorder.
p=progress.fresh(0,0);s=settlement.fresh();wallet={gold:0,tokens:0,tokens_bonus:0};
for(let week=0;week<64;week++){
 winOne(p,1000);close(p);s=freezeCurrent(s,p);
 progress.observe(p,week+1,0);
}
eq(s.entries.length,64);eq(settlement.pending(s).week,0);
winOne(p,1000);close(p);
const blockedRow=api.settlementRow(p,64,P),before=JSON.stringify(s);
bad(()=>settlement.freeze(s,p,blockedRow));eq(JSON.stringify(s),before);
eq(settlement.claim(s,wallet,s.entries[1].key),null);
let first;[s,wallet,first]=claimFirst(s,wallet);
s=freezeCurrent(s,p);eq(s.entries.length,64);eq(s.entries[0].week,1);
eq(s.entries[63].week,64);eq(s.lastFinalized,64);
eq(settlement.claim(s,wallet,first),null);
for(let week=1;week<=64;week++){
 eq(settlement.pending(s).week,week);
 [s,wallet]=claimFirst(s,wallet);
}
eq(wallet,{gold:65000,tokens:325,tokens_bonus:325});eq(settlement.pending(s),null);
// Missed 12 calendar weeks with pending full-map result. The opening
// ticket keeps the OLD week until terminal; the actual one played week
// is archived exactly once; unplayed weeks yield no reward.
p=progress.fresh(3,5);const active=progress.reserve(p,"full-map-old-week");
progress.observe(p,15,2);eq(p.week,3);eq(p.day,5);eq(p.clockWeek,15);
eq(api.settlementRow(p,3,P),null);
let r=progress.finish(p,active,true,1200,true);ok(r);
eq(r.week,3);eq(p.week,15);eq(p.day,2);eq(p.archive.length,1);eq(p.archive[0].week,3);
s=settlement.fresh();const row=api.settlementRow(p,3,P);ok(row);
s=settlement.freeze(s,p,row);eq(settlement.pending(s).week,3);
for(let unplayed=4;unplayed<15;unplayed++)eq(api.settlementRow(p,unplayed,P),null);
eq(progress.finish(p,active,true,1200,true),null);
eq(api.settlementRow(p,15,P),null);
eq(settlement.freeze(s,p,row),s);
// Lost active run across midnight: no unlock/reward. Archive zero total.
p=progress.fresh(10,5);const lost=progress.reserve(p,"full-map-lost");
progress.observe(p,11,0);ok(progress.finish(p,lost,false,0,false));
eq(p.week,11);eq(p.archive[0].total,0);eq(api.settlementRow(p,10,P),null);
// Out-of-order freeze should fail closed rather than pay a stale old week:
// existing contract monotonic watermark requires oldest-first integration.
p=progress.fresh(1,0);winOne(p);close(p);progress.observe(p,2,0);
winOne(p);close(p);s=settlement.fresh();
const w1=api.settlementRow(p,1,P),w2=api.settlementRow(p,2,P);
ok(w1&&w2);
const wrongOrder=settlement.freeze(s,p,w2);
bad(()=>settlement.freeze(wrongOrder,p,w1));
s=settlement.freeze(s,p,w1);s=settlement.freeze(s,p,w2);
eq(settlement.pending(s).week,1);
// Overflow of only the bonus balance fails and preserves old pair.
wallet={gold:0,tokens:0,tokens_bonus:2147483647};
const beforeW=JSON.stringify(wallet),beforeS=JSON.stringify(s);
bad(()=>settlement.claim(s,wallet,settlement.pending(s).key));
eq(JSON.stringify(wallet),beforeW);eq(JSON.stringify(s),beforeS);
console.log("PASS",n,"weekly queue/rollover assertions: 140 weeks cold round trips, 65 pending, old watermark, deferred calendar, unplayed weeks, chronological freeze, wallet bonus overflow; no native save changes.");
