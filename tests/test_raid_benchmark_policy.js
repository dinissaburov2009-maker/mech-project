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
const settlement=trans(F("LocalRaidSettlementDraft"),"LocalRaidSettlementDraft",["fresh","freeze","pending","claim"],{LocalRaidProgress:progress});
const api=trans(F("LocalRaidBenchmarkPolicy"),"LocalRaidBenchmarkPolicy",["scorePolicy","estimate","preview","settlementRow"],{LocalRaidScoreEstimator:estimator,LocalRaidProgress:progress});
const fixture=JSON.parse(fs.readFileSync(path.join(root,"data/raid_local_benchmark_policy_v1.json"),"utf8"));
const publicPrice=JSON.parse(fs.readFileSync(path.join(root,"data/raid_public_replay_leaderboard_observations.json"),"utf8"));
const historic=JSON.parse(fs.readFileSync(path.join(root,"data/raid_weekly_settlement_public_2018.json"),"utf8"));
const P=fixture.id;
let n=0;function eq(a,b){n++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
const damage=(positiveEntries,rawPositiveDamage)=>({positiveEntries,rawPositiveDamage,zeroEntries:0,negativeEntries:0,rawHealing:0});
function solo(tier,max,own,other,hits){
 const plan={tier:tier-1,team:1,key:"local-example",required:[1]},origin=[[max,max]],after=[[max-own-other,max]];
 const attr={start:max,end:max-own-other,ownActionLoss:own,opponentActionLoss:other,gained:0,ownActionLossEvents:own?1:0,opponentActionLossEvents:other?1:0};
 const summary={version:1,team:1,player:damage(1,100),opponent:damage(hits,hits?Math.max(1,other):0),completeActionStream:true,hpAttribution:attr};
 return [plan,{id:1,mapKey:plan.key,outcome:"win",evidence:{version:1,id:1,mapKey:plan.key,team:1,partial:false,initialClears:[],origin,current:after,events:[{kind:"stable",before:origin,after,added:[1],report:{cell:1,result:"youWon",summary}}]}}];
}
for(let tier=1;tier<=6;tier++){
 const pol=api.scorePolicy(tier-1);
 eq(pol.id,P);eq(pol.cap,fixture.caps[tier-1]);
 ok(estimator.validPolicy(pol));
 eq(api.estimate(...solo(tier,4000,0,0,0)).score,pol.cap);
 for(const hp of [1,50,100,500,3999]){
  let x=api.estimate(...solo(tier,4000,hp,0,0)),y=api.estimate(...solo(tier,4000,0,hp,1));
  ok(x.available&&y.available&&x.score>=y.score&&y.score>=1);
  ok(y.score<=pol.cap);
 }
}
for(const v of [-1,6,0.5,"1",null,NaN])eq(api.scorePolicy(v),null);
let [plan,term]=solo(2,2073,0,1,1);
eq(api.estimate(plan,term).score,2550); // illustrative one-hit scenario only
eq(api.estimate(...solo(3,1907,0,11,1)).score,3829);
eq(api.estimate(...solo(5,4085,432,2,1)).score,5974);
ok(api.estimate(...solo(5,4085,432,2,0)).score>api.estimate(...solo(5,4085,432,2,1)).score);
term.evidence.events[0].report.summary.completeActionStream=false;
eq(api.estimate(plan,term).available,false);
plan.tier=6;eq(api.estimate(plan,term).available,false);
// Every public-price bracket has an exact public video anchor. Historical
// row separately checked; other rows are local balance choices.
const prices=new Map(publicPrice.prize_preview_rows.flatMap(x=>x.rows).map(x=>[x[0],x.slice(1)]));
for (const [minimum,rank,gold,tokens,prov] of fixture.brackets){
 if(prov==="public-price")eq(prices.get(rank),[gold,tokens]);
 if(prov==="historical-price-2018")eq([rank,gold,tokens],[historic.settled.rank,historic.settled.gold,historic.settled.tokens]);
}
// Construct legal sequential merits for every attainable total, then verify
// monotonic offline economy and exact boundary row, not a population ranking.
function closed(total,week=7){
 const p=progress.fresh(week,0);let left=total;
 for(let i=0;i<6&&left>0;i++){
   let x=Math.min(left,fixture.caps[i]);let t=progress.reserve(p,"map-"+i);
   ok(progress.finish(p,t,true,x,true)!==null);left-=x;
   if(left>0)progress.observe(p,week,i+1);
 }
 progress.observe(p,week,6);ok(progress.valid(p));eq(left,0);return p;
}
eq(api.settlementRow(closed(0),7,P),null);
let last=null;
for(let total=1; total<=27300;total++){
 const p=closed(total),r=api.settlementRow(p,7,P);
 const b=fixture.brackets.find(x=>total>=x[0]);
 eq([r.rank,r.gold,r.tokens],[b[1],b[2],b[3]]);eq(r.score,total);
 eq(r.policy,P);ok(r.rankIsBenchmark&&r.final&&r.provenance==="local-final-policy");
 if(last)ok(r.rank<=last.rank&&r.gold>=last.gold&&r.tokens>=last.tokens);
 last=r;
}
let p=closed(27300),r=api.settlementRow(p,7,P),s=settlement.fresh();
eq(api.settlementRow(p,7,"unknown"),null);eq(api.settlementRow(p,8,P),null);
eq(api.settlementRow(p,"7",P),null);
eq(api.preview(p,P).claimable,false);
bad(()=>settlement.freeze(s,p,api.preview(p,P)));
let frozen=settlement.freeze(s,p,r),pending=settlement.pending(frozen),wallet={gold:120,tokens:50,tokens_bonus:10};
let tx=settlement.claim(frozen,wallet,pending.key);
eq(tx.wallet,{gold:340120,tokens:550,tokens_bonus:510});
eq(wallet,{gold:120,tokens:50,tokens_bonus:10});
eq(settlement.claim(tx.state,tx.wallet,pending.key),null);
progress.observe(p,8,0);eq(api.settlementRow(p,7,P),r);
eq(settlement.freeze(tx.state,p,api.settlementRow(p,7,P)),tx.state);
p.archive[0].best=[1301,2600,3900,5200,6500,7800];p.archive[0].total=27301;
ok(progress.valid(p));eq(api.settlementRow(p,7,P),null); // cap guard stricter than generic archive
p.archive[0].best=[1300,0,3900,0,0,0];p.archive[0].total=5200;
ok(progress.valid(p));eq(api.settlementRow(p,7,P),null); // no skipped tier
let active=progress.fresh(10,0),t=progress.reserve(active,"map-1");
progress.finish(active,t,true,1300,true);
eq(api.settlementRow(active,10,P),null);
let prev=api.preview(active,P);eq(prev.score,1300);eq(prev.final,false);eq(prev.claimable,false);
eq(api.preview(active,"legacy"),null);
console.log("PASS",n,"local merit score/rank + full weekly settlement assertions; all 27,300 attainable totals monotonic; public upper prices and historical fixture checked; no live ranking, native hook or APK.");
