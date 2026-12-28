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
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object|String)=/g,',$1=')
 .replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")')
 .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/\bint\(/g,'Math.trunc(').replace(/\.sort\(Array.NUMERIC\)/g,'.sort((a,b)=>a-b)');
 return vm.runInNewContext(s+'\n({'+names.join(',')+'})',env);
}
const F=name=>path.join(root,"scripts",name+".as");
const progress=trans(F("LocalRaidProgress"),"LocalRaidProgress",["fresh","clone","valid","canStart","reserve","finish","observe","total"]);
const evidence=trans(F("LocalRaidBattleReportEvidence"),"LocalRaidBattleReportEvidence",["validSummary","summarize"]);
const estimator=trans(F("LocalRaidScoreEstimator"),"LocalRaidScoreEstimator",["estimate","validPolicy"],{LocalRaidBattleReportEvidence:evidence});
const settlement=trans(F("LocalRaidSettlementDraft"),"LocalRaidSettlementDraft",["fresh","valid","freeze","pending","claim"],{LocalRaidProgress:progress});
const api=trans(F("LocalRaidBenchmarkPolicy"),"LocalRaidBenchmarkPolicy",["scorePolicy","estimate","preview","settlementRow","POLICY_ID"],{LocalRaidScoreEstimator:estimator,LocalRaidProgress:progress});
const fixture=JSON.parse(fs.readFileSync(path.join(root,"data/raid_local_benchmark_policy_v1.json"),"utf8"));
const publicPrice=JSON.parse(fs.readFileSync(path.join(root,"data/raid_public_replay_leaderboard_observations.json"),"utf8"));
const historic=JSON.parse(fs.readFileSync(path.join(root,"data/raid_weekly_settlement_public_2018.json"),"utf8"));
const P=fixture.id;
const calendar=trans(F("LocalRaidCalendar"),"LocalRaidCalendar",["locateAtAnchor","freshAtAnchor","observeAtAnchor"],{LocalRaidProgress:progress});
const weekly=trans(F("LocalRaidWeeklyDraft"),"LocalRaidWeeklyDraft",["fresh","valid","observe","reserve","finish","validRotation"],{LocalRaidProgress:progress,LocalRaidCalendar:calendar,LocalRaidScoreEstimator:estimator});
const econ=trans(F("LocalRaidFirstClearEconomy"),"LocalRaidFirstClearEconomy",["basePreview","configured","finish"],{LocalRaidBenchmarkPolicy:api,LocalRaidWeeklyDraft:weekly});
const mapPlan=trans(F("LocalRaidMapPlan"),"LocalRaidMapPlan",["build","proof"]);
const coord=trans(F("LocalRaidWeeklyCoordinator"),"LocalRaidWeeklyCoordinator",["rotation","fresh","valid","observe","prepareReserve","reserve","checkpoint","resume","finish","discardIncompatible","matchesBase","SESSION_KEY"],{
 LocalRaidWeeklyDraft:weekly,LocalRaidMapPlan:mapPlan,LocalRaidFirstClearEconomy:econ,LocalRaidBenchmarkPolicy:api,LocalRaidProgress:progress,LocalRaidSettlementDraft:settlement});
const D=86400000,anchor=1797928569000;
const copy=x=>JSON.parse(JSON.stringify(x));
let n=0;function eq(a,b){n++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
// Actual checked-in PUBLIC visual registry literals -> MapPlan.build. Exact
// source capture files are generated/owner-specific: the two captures are
// deliberately synthetic native-shaped plans with IDs #468/#467 here.
const literals=[...fs.readFileSync(F("OfflineRaidVisualCandidates"),"utf8").matchAll(/c=JSON\.parse\(("(?:\\.|[^"\\])*")\);break;/g)].map(x=>JSON.parse(JSON.parse(x[1])));
eq(literals.length,4);
const entries=literals.map(c=>{
 const rosters=c.rosters.map(r=>({type:r.type,mapCount:r.mapCount,members:r.members.map(m=>m.parts.map(p=>({slot:p.slot,item:p.item,original:p.item,color:p.color})))}));
 const plan=mapPlan.build({...c,rosters});
 plan.nativeShapeKey=plan.key;plan.key=c.key;plan.captureEquivalent=false;
 return {plan,multiplier:c.multiplier};
});
for(const [id,tier,team] of [[468,0,1],[467,3,2]]){
 const members=Array.from({length:team},(_,i)=>[{slot:"torso",item:100+i,original:100+i,color:0},{slot:"leg",item:200+i,original:200+i,color:0}]);
 const c={raidID:id,currentLevel:tier,mechsPerPlayer:team,mapLayout:{themeID:1,layout:{rows:3,columns:3,startLocation:8,layout:"BS_2|ME_5"}},
 rosters:[{type:"BS",mapCount:1,members},{type:"ME",mapCount:1,members}]};
 entries.push({plan:mapPlan.build(c),multiplier:1});
}
entries.sort((a,b)=>a.plan.tier-b.plan.tier);
const rot=coord.rotation(entries);
eq(rot.maps.map(x=>x.raidID),[468,1900001021,1900001031,467,1900001051,1900001061]);
eq(rot.maps.map(x=>x.multiplier),[1,1.5,1.5,1,2,2]);
const corrupt=copy(entries);corrupt[1].multiplier=2;bad(()=>coord.rotation(corrupt));
const wrong=copy(entries);wrong[5].plan.key="wrong";bad(()=>coord.rotation(wrong));
const amended=copy(entries);amended[0].plan.tiles[2].members[0][0].color=1;
const changedRotation=coord.rotation(amended);
const stats=team=>Array.from({length:team},()=>({hp:1000,hpMax:1000,energy:100,energyRegeneration:10,heat:100,heatCooling:10,bullets:0,rockets:0,missionOriginValuesCreated:true,energyOrigin:100,energyRegenerationOrigin:10,heatOrigin:100,heatCoolingOrigin:10,bulletsOrigin:0,rocketsOrigin:0}));
const rows=s=>s.map(x=>[x.hp,x.hpMax]);
const equip=team=>JSON.stringify(Array.from({length:team},(_,i)=>[[i+1,"leg",0,200+i,0,0,10],[i+1,"torso",0,100+i,0,0,10]]).flat());
function freshSnap(a){
 const m=a.map,t=a.ticket,ss=stats(m.team),h=rows(ss);
 return {version:1,ticket:copy(t),raidID:m.raidID,team:m.team,equipment:equip(m.team),position:m.start,activeMech:1,
 mode:Math.floor(m.tier/2),difficulty:Math.floor(m.tier/2)+1,color:1,flag:"",gold:0,xp:0,progress:[],damaged:[],stats:ss,startPairs:[],
 evidence:{version:1,id:t.id,mapKey:t.mapKey,team:m.team,partial:false,origin:h,current:copy(h),initialClears:[],events:[]}};
}
const status=hp=>[2,hp,100,0,0,0,4,0,0,0,0,0,"X"].join("_");
function transition(s,cell,kind="stable",damage=0,report=true){
 const p=copy(s),before=rows(p.stats);p.stats[0].hp-=damage;const after=rows(p.stats);
 p.progress.push(cell);p.position=cell;
 const event={kind,before,after,added:[cell]};
 if(report)event.report={cell,result:"youWon",summary:evidence.summarize({replay:"2-FW-S1",status1:status(before[0][0])+status(after[0][0]),
 status2:status(500)+status(500),playerDamage:[{playerItemID:5,damage:500}],opponentDamage:[{itemID:20,damage}]},p.team)};
 p.evidence.events.push(event);p.evidence.current=after;return p;
}
function profile(m,t,snap){
 return {missionID:t.missionID,currentStoryID:2,mission_layout:m.layout,mission_rows:m.rows,mission_columns:m.columns,mission_themeID:m.theme,
 mission_startingPosition:m.start,mission_progress:snap.progress,mission_mechStats:snap.stats};
}
const baseWallet={gold:4000,tokens:20,tokens_bonus:5,inventory:["keep"],XP:123};
const untouched={practice:{version:1,sequence:99,pending:{ticket:{scope:"public-visual-practice",id:99}}},campaign:{missionID:0},arena:{wins:12}};
function makeRoot(now=anchor){return {session:coord.fresh(now,anchor,rot),settlement:settlement.fresh(),wallet:copy(baseWallet),...copy(untouched)}}
let writes=0;
function commit(r,tx,fail=false){
 ok(tx);ok(coord.matchesBase(r.session,r.settlement,r.wallet,tx));
 if(fail)return r; // model synchronous commit refusal only, not AIR uncertainty
 writes++;
 const x=copy({...r,session:tx.session,settlement:tx.settlement,wallet:tx.wallet||r.wallet});ok(coord.valid(x.session,rot));
 for(const k of Object.keys(untouched))eq(x[k],untouched[k]);
 return x;
}
function reserve(r,now){
 const a=coord.prepareReserve(r.session,r.settlement,rot,now);ok(a.ticket);eq(a.ticket.scope,"weekly-local");eq(a.ticket.rotationId,rot.id);
 let snap=freshSnap(a),practice=copy(snap);practice.ticket.scope="public-visual-practice";
 eq(coord.reserve(r.session,r.settlement,rot,now,practice),null);
 const tx=coord.reserve(r.session,r.settlement,rot,now,snap);eq(r.session.checkpoint,null);
 r=commit(r,tx);
 eq(coord.prepareReserve(r.session,r.settlement,rot,now).ticket,null);
 eq(coord.resume(r.session,rot,snap.equipment).checkpoint,snap);
 eq(coord.resume(r.session,rot,"different").incompatible,true);
 return [r,a];
}
function win(r,a,now,loss=0,withReport=true){
 const m=a.map,t=a.ticket;
 for(const cell of m.required.slice(0,-1)){
  const next=transition(r.session.checkpoint,cell,"stable",0,withReport);
  const old=JSON.stringify(r),tx=coord.checkpoint(r.session,r.settlement,rot,now,next);
  ok(tx);eq(JSON.stringify(r),old);
  r=commit(r,tx); // cold serialization after every native stable checkpoint
 }
 const last=transition(r.session.checkpoint,m.required[m.required.length-1],"terminal",loss,withReport);
 const terminal={...copy(t),outcome:"win",evidence:last.evidence},p=profile(m,t,last);
 eq(coord.finish(r.session,r.settlement,r.wallet,rot,now,{...terminal,scope:"public-visual-practice"},p,m.required.length,0),null);
 eq(coord.finish(r.session,r.settlement,r.wallet,rot,now,terminal,p,m.required.length,1),null);
 const partialP=copy(p);partialP.mission_progress.pop();
 eq(coord.finish(r.session,r.settlement,r.wallet,rot,now,terminal,partialP,m.required.length,0),null);
 const tx=coord.finish(r.session,r.settlement,r.wallet,rot,now,terminal,p,m.required.length,0);ok(tx);
 const prev=JSON.stringify(r),failed=commit(r,tx,true);eq(JSON.stringify(failed),prev);
 const next=commit(r,tx);
 eq(coord.finish(next.session,next.settlement,next.wallet,rot,now,terminal,p,m.required.length,0),null);
 ok(!coord.matchesBase(next.session,next.settlement,next.wallet,tx));
 eq(next.session.checkpoint,null);return [next,tx];
}
let r=makeRoot();
ok(!coord.valid(r.session,changedRotation));
for(let tier=0;tier<6;tier++){
 const now=anchor+tier*D;let a;[r,a]=reserve(r,now);
 eq(a.ticket.tier,tier);eq(a.ticket.mapKey,rot.maps[tier].key);
 let tx;[r,tx]=win(r,a,now);
 eq(tx.result.ledger.firstClear,true);eq(tx.result.scored,true);
 eq(tx.result.score,1300*(tier+1));eq(tx.reward,econ.basePreview(tier)&&{gold:econ.basePreview(tier).gold,tokens:econ.basePreview(tier).tokens});
 // Same-day repeat with fewer points or equal: no extra currency.
 [r,a]=reserve(r,now);[r,tx]=win(r,a,now,25);
 eq(tx.result.ledger.firstClear,false);eq(tx.reward,null);
}
eq(r.wallet.gold,50000);eq(r.wallet.tokens,46);eq(r.wallet.tokens_bonus,31);eq(progress.total(r.session.weekly.progress),27300);
const closed=coord.observe(r.session,r.settlement,rot,anchor+6*D);
r=commit(r,closed);eq(settlement.pending(r.settlement).rank,1);eq(settlement.pending(r.settlement).gold,340000);
eq(coord.prepareReserve(r.session,r.settlement,rot,anchor+6*D).ticket,null);
// Concurrent native claim invalidates any stale coordinator proposal.
const stale=coord.observe(r.session,r.settlement,rot,anchor+7*D);
const claim=settlement.claim(r.settlement,r.wallet,settlement.pending(r.settlement).key);
r=copy({...r,settlement:claim.state,wallet:claim.wallet});eq(coord.matchesBase(r.session,r.settlement,r.wallet,stale),false);
r=commit(r,coord.observe(r.session,r.settlement,rot,anchor+7*D));eq(r.session.weekly.progress.week,1);
eq(settlement.pending(r.settlement),null);
// Changed equipment may discard ONLY exact pending ticket/revision after native validation and confirmation.
r=makeRoot();let a;[r,a]=reserve(r,anchor);
const t=a.ticket,rev=r.session.revision;
eq(coord.discardIncompatible(r.session,r.settlement,r.wallet,rot,anchor,t,rev,"unequal",false,true),null);
eq(coord.discardIncompatible(r.session,r.settlement,r.wallet,rot,anchor,t,rev,"unequal",true,false),null);
eq(coord.discardIncompatible(r.session,r.settlement,r.wallet,rot,anchor,t,rev+1,"unequal",true,true),null);
eq(coord.discardIncompatible(r.session,r.settlement,r.wallet,rot,anchor,t,rev,r.session.checkpoint.equipment,true,true),null);
const abandon=coord.discardIncompatible(r.session,r.settlement,r.wallet,rot,anchor,t,rev,"unequal",true,true);
r=commit(r,abandon);eq(abandon.reward,null);eq(r.session.checkpoint,null);eq(progress.total(r.session.weekly.progress),0);
// A pending old-week attempt survives a 12-week lapse; only that played week is frozen immediately.
r=makeRoot();[r,a]=reserve(r,anchor);
r=commit(r,coord.observe(r.session,r.settlement,rot,anchor+12*7*D));
eq(r.session.weekly.progress.week,0);eq(r.session.weekly.progress.clockWeek,12);
let tx;[r,tx]=win(r,a,anchor+12*7*D);
eq(r.session.weekly.progress.week,12);eq(r.session.weekly.progress.archive.length,1);
eq(settlement.pending(r.settlement).week,0);eq(tx.reward,{gold:3000,tokens:2});
eq(coord.resume(r.session,rot,"anything"),null);
// Missing native report => full map may end, but no score or money.
r=makeRoot();[r,a]=reserve(r,anchor);[r,tx]=win(r,a,anchor,0,false);
eq(tx.result.scored,false);eq(tx.reward,null);eq(r.wallet,baseWallet);
eq(progress.total(r.session.weekly.progress),0);
// Stable checkpoint corruption/rewind and fabricated complete journal after missing one refused.
r=makeRoot();[r,a]=reserve(r,anchor);
let next=transition(r.session.checkpoint,a.map.required[0]);
let changed=copy(next);changed.equipment="different";
eq(coord.checkpoint(r.session,r.settlement,rot,anchor,changed),null);
r=commit(r,coord.checkpoint(r.session,r.settlement,rot,anchor,next));
let rewind=copy(r.session.checkpoint);rewind.progress=[];eq(coord.checkpoint(r.session,r.settlement,rot,anchor,rewind),null);
let missing=copy(r.session.checkpoint);missing.evidence=null;r=commit(r,coord.checkpoint(r.session,r.settlement,rot,anchor,missing));
eq(coord.checkpoint(r.session,r.settlement,rot,anchor,next),null);
// A persisted map with only a pending ledger or only a checkpoint cannot resume.
let invalid=copy(r.session);invalid.checkpoint=null;ok(!coord.valid(invalid,rot));
invalid=copy(r.session);invalid.weekly.attempt.map.shape="altered";ok(!coord.valid(invalid,rot));
// Archive catch-up: construct two actually scored old weeks without freeze via
// WeeklyDraft only to test chronological recovery, not a legacy conversion.
r=makeRoot();[r,a]=reserve(r,anchor);[r,tx]=win(r,a,anchor);
r=commit(r,coord.observe(r.session,r.settlement,rot,anchor+7*D));
[r,a]=reserve(r,anchor+7*D);[r,tx]=win(r,a,anchor+7*D);
r=commit(r,coord.observe(r.session,r.settlement,rot,anchor+14*D));
eq(r.settlement.entries.map(x=>x.week),[0,1]);
eq(settlement.pending(r.settlement).week,0);
// Build synthetic policy-bound historic week ledgers without settlement to
// exercise recovery before the 4-slot progress archive would compact.
function quickWin(weeklyState,now){
 const a=weekly.reserve(weeklyState,now);ok(a.ticket);
 const snap=freshSnap({ticket:{...a.ticket,scope:"weekly-local",rotationId:rot.id,missionID:1000000000+a.ticket.id},map:a.map});
 let cur=snap;
 for(const cell of a.map.required)cur=transition(cur,cell,"stable");
 const term={...cur.ticket,outcome:"win",evidence:cur.evidence};
 const d=weekly.finish(a.state,a.ticket,term,true);ok(d.result.scored);return d.state;
}
r=makeRoot();let state=r.session.weekly;
for(let week=0;week<5;week++){
 state=quickWin(state,anchor+week*7*D);
 if(week<4)state=weekly.observe(state,anchor+(week+1)*7*D);
}
r.session.weekly=state;ok(coord.valid(r.session,rot));eq(state.progress.archive.length,4);eq(r.settlement.entries.length,0);
const recovery=coord.observe(r.session,r.settlement,rot,anchor+5*7*D);
eq(recovery.settlement.entries.map(x=>x.week),[0,1,2,3,4]);
r=commit(r,recovery);eq(r.session.weekly.progress.archive[0].week,1);
eq(settlement.pending(r.settlement).week,0);
// Reordered AMF fields on cold load do not change semantic identity.
const reverseObj=x=>x&&typeof x==="object"?(Array.isArray(x)?x.map(reverseObj):Object.fromEntries(Object.entries(x).reverse().map(([k,v])=>[k,reverseObj(v)]))):x;
ok(coord.valid(reverseObj(r.session),rot));
const q=coord.observe(r.session,r.settlement,rot,anchor+5*7*D);
ok(coord.matchesBase(reverseObj(r.session),reverseObj(r.settlement),r.wallet,q));
console.log("PASS",n,"coordinator assertions;",writes,"simulated one-write commits; 4 actual public registry plans + 2 synthetic capture shapes; full six-day, cold checkpoints, stale wallet/ledger, missing reports, equipment discard, rollover. No native activation or real save I/O.");
