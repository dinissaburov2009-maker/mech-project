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
const progress=trans(F("LocalRaidProgress"),"LocalRaidProgress",["fresh","clone","valid","canStart","reserve","finish","observe","total"]);
const evidence=trans(F("LocalRaidBattleReportEvidence"),"LocalRaidBattleReportEvidence",["validSummary","summarize"]);
const estimator=trans(F("LocalRaidScoreEstimator"),"LocalRaidScoreEstimator",["estimate","validPolicy"],{LocalRaidBattleReportEvidence:evidence});
const settlement=trans(F("LocalRaidSettlementDraft"),"LocalRaidSettlementDraft",["fresh","freeze","pending","claim"],{LocalRaidProgress:progress});
const api=trans(F("LocalRaidBenchmarkPolicy"),"LocalRaidBenchmarkPolicy",["scorePolicy","estimate","preview","settlementRow","POLICY_ID"],{LocalRaidScoreEstimator:estimator,LocalRaidProgress:progress});
const fixture=JSON.parse(fs.readFileSync(path.join(root,"data/raid_local_benchmark_policy_v1.json"),"utf8"));
const publicPrice=JSON.parse(fs.readFileSync(path.join(root,"data/raid_public_replay_leaderboard_observations.json"),"utf8"));
const historic=JSON.parse(fs.readFileSync(path.join(root,"data/raid_weekly_settlement_public_2018.json"),"utf8"));
const P=fixture.id;
const calendar=trans(F("LocalRaidCalendar"),"LocalRaidCalendar",["locateAtAnchor","freshAtAnchor","observeAtAnchor"],{LocalRaidProgress:progress});
const weekly=trans(F("LocalRaidWeeklyDraft"),"LocalRaidWeeklyDraft",["fresh","valid","observe","reserve","finish","validRotation"],{LocalRaidProgress:progress,LocalRaidCalendar:calendar,LocalRaidScoreEstimator:estimator});
const econ=trans(F("LocalRaidFirstClearEconomy"),"LocalRaidFirstClearEconomy",["basePreview","configured","finish"],{LocalRaidBenchmarkPolicy:api,LocalRaidWeeklyDraft:weekly});
const D=86400000,anchor=1797928569000;
const rot={version:1,id:"synthetic-weekly-v1",allowApproximate:true,maps:Array.from({length:6},(_,tier)=>({tier,key:"test-"+tier,team:1,required:[tier+1],provenance:tier===0||tier===3?"original-capture":"local-approx",policy:api.scorePolicy(tier)}))};
const gold=[3000,5000,7000,9000,10000,12000],tokens=[2,2,4,4,6,8];
const copy=x=>JSON.parse(JSON.stringify(x));
let n=0;function eq(a,b){n++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
const status=hp=>[2,hp,100,0,0,0,4,0,0,0,0,0,"X"].join("_");
function terminal(a,loss=0,report=true){
 const t=a.ticket,m=a.map,before=[[1000,1000]],after=[[1000-loss,1000]],
 summary=evidence.summarize({replay:"2-FW-S1",status1:status(1000)+status(1000-loss),status2:status(500)+status(500),playerDamage:[],opponentDamage:[{itemID:20,damage:loss}]},1);
 const event={kind:"stable",before,after,added:[m.required[0]]};
 if(report)event.report={cell:m.required[0],result:"youWon",summary};
 return {id:t.id,mapKey:t.mapKey,scope:"weekly-local",rotationId:rot.id,week:t.week,day:t.day,tier:t.tier,outcome:"win",evidence:{version:1,id:t.id,mapKey:t.mapKey,team:m.team,partial:false,initialClears:[],origin:before,current:after,events:[event]}};
}
const baseWallet={gold:4000,tokens:20,tokens_bonus:5,inventory:["keep"],xp:100,clanCoins:10};
let s=weekly.fresh(anchor,anchor,rot),w=copy(baseWallet);
ok(econ.configured(s,P));eq(econ.configured(s,"legacy"),false);
for(let tier=0;tier<6;tier++){
 eq(econ.basePreview(tier),{gold:gold[tier],tokens:tokens[tier],provenance:"observed-public-base",claimable:false});
 let a=weekly.reserve(s,anchor+tier*D);
 ok(a.ticket);eq(a.ticket.tier,tier);
 const oldS=JSON.stringify(a.state),oldW=JSON.stringify(w);
 let tx=econ.finish(a.state,w,a.ticket,terminal(a),true,P);ok(tx);
 eq(JSON.stringify(a.state),oldS);eq(JSON.stringify(w),oldW);
 eq(tx.result.ledger.firstClear,true);eq(tx.result.scored,true);
 eq(tx.reward,{gold:gold[tier],tokens:tokens[tier]});eq(tx.displayOnly,true);eq(tx.network,false);
 eq(tx.wallet.gold,w.gold+gold[tier]);eq(tx.wallet.tokens,w.tokens+tokens[tier]);eq(tx.wallet.tokens_bonus,w.tokens_bonus+tokens[tier]);
 s=copy(tx.state);w=copy(tx.wallet);
 eq(econ.finish(s,w,a.ticket,terminal(a),true,P),null);
 // Same-day replay: best retained if lower, no additional wallet grant.
 a=weekly.reserve(s,anchor+tier*D);tx=econ.finish(a.state,w,a.ticket,terminal(a,25),true,P);
 ok(tx.result.scored);eq(tx.result.ledger.firstClear,false);eq(tx.reward,null);eq(tx.receipt,null);eq(tx.displayOnly,false);eq(tx.wallet,w);
 s=copy(tx.state);w=copy(tx.wallet);
}
eq(w,{gold:50000,tokens:46,tokens_bonus:31,inventory:["keep"],xp:100,clanCoins:10});
eq(progress.total(s.progress),27300);
s=weekly.observe(s,anchor+6*D);
eq(weekly.reserve(s,anchor+6*D).ticket,null);
const final=api.settlementRow(s.progress,0,P),frozen=settlement.freeze(settlement.fresh(),s.progress,final);
const claim=settlement.claim(frozen,w,settlement.pending(frozen).key);
eq(claim.wallet,{gold:390000,tokens:546,tokens_bonus:531,inventory:["keep"],xp:100,clanCoins:10});
eq(settlement.claim(claim.state,claim.wallet,settlement.pending(frozen).key),null);
s=weekly.observe(s,anchor+7*D);let a=weekly.reserve(s,anchor+7*D);
let tx=econ.finish(a.state,claim.wallet,a.ticket,terminal(a),true,P);ok(tx.result.ledger.firstClear);eq(tx.reward,{gold:3000,tokens:2});
eq(tx.wallet.gold,393000);eq(tx.wallet.tokens,548);
for(const v of [-1,6,"0",null,1.5])eq(econ.basePreview(v),null);
// Wrong scope, map, rotation or proof: no proposal, no payment.
s=weekly.fresh(anchor,anchor,rot);a=weekly.reserve(s,anchor);w=copy(baseWallet);
for(const mutate of [x=>x.scope="public-visual-practice",x=>x.rotationId="foreign",x=>x.id++,x=>x.mapKey="other",x=>x.tier++]){
 const t=terminal(a);mutate(t);eq(econ.finish(a.state,w,a.ticket,t,true,P),null);
}
eq(econ.finish(a.state,w,a.ticket,terminal(a),false,P),null);
let unscored=econ.finish(a.state,w,a.ticket,terminal(a,0,false),true,P);
eq(unscored.result.scored,false);eq(unscored.wallet,w);eq(unscored.reward,null);
for(const outcome of ["loss","abort"]){
 const t=terminal(a);t.outcome=outcome;t.evidence=null;
 const x=econ.finish(a.state,w,a.ticket,t,false,P);eq(x.reward,null);eq(x.wallet,w);
}
const oldS=JSON.stringify(a.state);
for(const field of ["gold","tokens","tokens_bonus"]){
 let overflow={...w,[field]:2147483647};const old=JSON.stringify(overflow);
 bad(()=>econ.finish(a.state,overflow,a.ticket,terminal(a),true,P));
 eq(JSON.stringify(overflow),old);eq(JSON.stringify(a.state),oldS);
}
bad(()=>econ.finish(a.state,w,a.ticket,terminal(a),true,"legacy"));
let forged=copy(a.state);forged.attempt.map.policy.id="legacy";
ok(weekly.valid(forged));eq(econ.configured(forged,P),false);
let altered=copy(rot);altered.maps[3].policy.cap=9999;
ok(weekly.validRotation(altered));eq(econ.configured(weekly.fresh(anchor,anchor,altered),P),false);
let pin=weekly.observe(a.state,anchor+8*D);eq(pin.progress.week,0);
tx=econ.finish(pin,w,pin.attempt.ticket,terminal(a),true,P);
eq(tx.result.week,0);eq(tx.state.progress.week,1);eq(tx.state.progress.archive[0].week,0);eq(tx.reward,{gold:3000,tokens:2});
ok(api.settlementRow(tx.state.progress,0,P));
console.log("PASS",n,"first-clear economy/weekly full-map proof assertions; all six base rewards 46000G/26T, replays zero, scope/legacy/overflow refused, committed first-clear + weekly claim aggregate and rollover; actual source translation, no native activation.");
