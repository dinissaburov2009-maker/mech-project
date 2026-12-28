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
 .replace(/\bprivate static var (\w+):\w+/g,'let $1').replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object|String)=/g,',$1=')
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

const W="mechLocalRaidWeeklyV1",L="mechLocalRaidSettlementV1";
const walletApi=()=>trans(F("LocalRaidDurableWallet"),"LocalRaidDurableWallet",["commitWeekly","claim"],{LocalRaidWeeklyCoordinator:coord,LocalRaidSettlementDraft:settlement,LocalRaidFirstClearEconomy:econ});
function storeFresh(){
 const data={profile:{...copy(baseWallet),missionID:0,mission_layout:""},other:copy(untouched)};
 const live=copy(data.profile),frozen=copy(data.profile);let writes=0,flushed=null;
 return {live,frozen,store:{data,flush(){writes++;flushed=copy(data);return "flushed"}},writes:()=>writes,flushed:()=>flushed};
}
function load(x){return {hadSession:Object.hasOwn(x.store.data,W),hadSettlement:Object.hasOwn(x.store.data,L),session:x.store.data[W]||coord.fresh(anchor,anchor,rot),settlement:x.store.data[L]||settlement.fresh(),rotation:rot}}
function doCommit(api,x,base,tx){const count=x.writes();api.commitWeekly(x.store,x.live,base,tx,x.frozen);eq(x.writes(),count+1);eq(x.flushed(),x.store.data);eq(x.store.data.other,untouched);eq(x.store.data.profile.inventory,baseWallet.inventory);eq(x.store.data.profile.XP,123)}
function start(api,x){
 const base=load(x),a=coord.prepareReserve(base.session,base.settlement,rot,anchor),snap=freshSnap(a);
 const tx=coord.reserve(base.session,base.settlement,rot,anchor,snap);doCommit(api,x,base,tx);return a;
}
function terminal(api,x,a,report=true){
 const m=a.map,t=a.ticket;
 for(const cell of m.required.slice(0,-1)){const base=load(x),next=transition(base.session.checkpoint,cell,"stable",0,report);doCommit(api,x,base,coord.checkpoint(base.session,base.settlement,rot,anchor,next))}
 const base=load(x),last=transition(base.session.checkpoint,m.required.at(-1),"terminal",0,report);
 const tx=coord.finish(base.session,base.settlement,x.store.data.profile,rot,anchor,{...copy(t),outcome:"win",evidence:last.evidence},profile(m,t,last),m.required.length,0);
 ok(tx);return [base,tx];
}

// Actual display gate and pilot methods, extracted intact from their AS3 source.
function method(name,source){
 const start=source.indexOf("function "+name+"(");assert(start>=0);
 const brace=source.indexOf("{",start);let level=1,i=brace+1;
 for(;i<source.length&&level;i++){if(source[i]==="{")level++;if(source[i]==="}")level--}
 assert.equal(level,0);
 return source.slice(start,i)
 .replace(/function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)')
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Object|Number|int|Boolean)=/g,',$1=')
 .replace(/catch\((\w+):Error\)/g,'catch($1)').replace(/ as Class/g,'').replace(/\buint\(/g,'toUint(');
}
const sessionSource=fs.readFileSync(F("LocalRaidMapSession"),"utf8"),pilotSource=fs.readFileSync(F("LocalRaidMapPilot"),"utf8");
let prepaid=fs.readFileSync(F("LocalRaidPrepaidRewards"),"utf8");
prepaid=prepaid.replace(/package\s*\{\s*import flash.utils.Dictionary;\s*public class LocalRaidPrepaidRewards\s*\{/,'').replace(/\}\s*\}\s*$/,'')
.replace(/\bprivate static var (\w+):\w+/g,'let $1').replace(/\bprivate static const (\w+):\w+/g,'const $1')
.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)').replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Object|Number|int)=/g,',$1=')
.replace(/receipt\.receipt\.key is String/g,'typeof receipt.receipt.key === "string"')
.replace(/new Dictionary\(true\)/g,'new WeakMap()')
.replace(/\b(owners|rows|seen)\[([^\]]+)\]\s*=(?!=)\s*([^;]+);/g,'$1.set($2,$3);')
.replace(/\b(owners|rows|seen)\[([^\]]+)\]/g,'$1.get($2)');
const prepaidApi=vm.runInNewContext(prepaid+'\n({arm,armFirst,clear,bind,consume})');
function committed(x,tx,t){
 let dm={guestSharedObject:x.store,myProfile:x.live};let env={owner:dm,ticket:t,settled:true,weeklyDisplayTx:tx,weeklyDisplayTaken:false,baseline:{profile:x.frozen},
 owns:d=>d===dm,weeklyActive:()=>true,rawIdle:()=>true,integer:(v,lo,hi)=>Number.isInteger(v)&&v>=lo&&v<=hi};
 let api=vm.runInNewContext(method("committedWeeklyDisplay",sessionSource)+'\n({committedWeeklyDisplay})',env);
 return {dm,env,api};
}
function pilot(f,enabled=true){
 const rows=[];let apiPilot;const screen={setPrizes(g,x,a,n,r){eq(apiPilot.showEarnedPrizes(screen),false);rows.push([g,x,a,n,r.gold,r.tokens])}};
 const sm={screenBattleResult:screen,isScreenOpened:n=>n==="screenBattleResult"};
 function R(o){Object.assign(this,o,{items:[],boxes:[]})};
 const env={data:()=>f.dm,screens:()=>sm,renderingWeekly:false,FIRST_CLEAR_PRESENTATION:enabled,LocalRaidWeeklyNativeStore:{ENABLED:true},
 LocalRaidMapSession:f.api,LocalRaidPrepaidRewards:prepaidApi,getDefinitionByName:()=>R,toUint:x=>x>>>0,trace:()=>{}};
 apiPilot=vm.runInNewContext(method("showEarnedPrizes",pilotSource)+'\n'+method("displayedScore",pilotSource)+'\n({showEarnedPrizes,displayedScore})',env);
 return {api:apiPilot,screen,rows,env};
}
let wa=walletApi(),x=storeFresh(),a=start(wa,x),[base,tx]=terminal(wa,x,a);
let f=committed(x,tx,a.ticket);eq(f.api.committedWeeklyDisplay(f.dm),null); // preflush no identity
doCommit(wa,x,base,tx);f=committed(x,tx,a.ticket);let p=pilot(f);
eq(p.api.displayedScore(),1300);eq(p.api.showEarnedPrizes({}),false);eq(p.api.showEarnedPrizes(p.screen),true);eq(p.rows,[[3000,0,0,0,3000,2]]);
eq(p.api.showEarnedPrizes(p.screen),false);eq(p.api.displayedScore(),1300);eq(x.store.data.profile.gold,7000);
eq(x.live.gold,7000);eq(x.frozen.gold,7000);eq(x.store.data.profile.tokens,22);eq(x.writes(),3);
f=committed(x,tx,a.ticket);p=pilot(f,false);eq(p.api.showEarnedPrizes(p.screen),false);eq(p.api.displayedScore(),0);
f=committed(x,tx,a.ticket);f.env.settled=false;p=pilot(f);eq(p.api.showEarnedPrizes(p.screen),false);eq(p.api.displayedScore(),0);
f=committed(x,tx,a.ticket);x.live.gold++;p=pilot(f);eq(p.api.showEarnedPrizes(p.screen),false);eq(p.api.displayedScore(),0);x.live.gold--;
f=committed(x,tx,a.ticket);x.store.data[W]=copy(x.store.data[W]);p=pilot(f);eq(p.api.showEarnedPrizes(p.screen),false);eq(p.api.displayedScore(),0);
x=storeFresh();wa=walletApi();a=start(wa,x);[base,tx]=terminal(wa,x,a,false);doCommit(wa,x,base,tx);f=committed(x,tx,a.ticket);p=pilot(f);eq(p.api.displayedScore(),0);eq(p.api.showEarnedPrizes(p.screen),false);
x=storeFresh();wa=walletApi();a=start(wa,x);[base,tx]=terminal(wa,x,a);doCommit(wa,x,base,tx);a=start(wa,x);[base,tx]=terminal(wa,x,a);doCommit(wa,x,base,tx);f=committed(x,tx,a.ticket);p=pilot(f);eq(p.api.displayedScore(),1300);eq(p.api.showEarnedPrizes(p.screen),false);eq(x.live.gold,7000);
console.log("PASS "+n+" source-translated actual durable coordinator, ephemeral display guard, exact native result renderer, replay/stale/unscored/refusal assertions; no Android.");
