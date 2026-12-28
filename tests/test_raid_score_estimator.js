const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
function trans(file,cls){
 let s=fs.readFileSync(path.resolve(__dirname,"../scripts/"+file+".as"),"utf8");
 s=s.replace(new RegExp("package\\s*\\{\\s*public\\s+class\\s+"+cls+"\\s*\\{"),"").replace(/\}\s*\}\s*$/,"");
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
 s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
 s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
 s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Number|int|Array|Object)=/g,",$1=").replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")').replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/catch\((\w+):Error\)/g,"catch($1)").replace(/\bint\(/g,"Math.trunc(");
 return s;
}
const r=vm.runInNewContext(trans("LocalRaidBattleReportEvidence","LocalRaidBattleReportEvidence")+"\n({summarize,validSummary})");
const api=vm.runInNewContext(trans("LocalRaidScoreEstimator","LocalRaidScoreEstimator")+"\n({estimate})",{LocalRaidBattleReportEvidence:r});
const policy={provenance:"local-estimate",cap:1300,ownWeight:.25,enemyWeight:1,unknownWeight:1,enemyPositiveEntryPenalty:30};
const damage=(positiveEntries,rawPositiveDamage)=>({positiveEntries,rawPositiveDamage,zeroEntries:0,negativeEntries:0,rawHealing:0});
function example(team,loss,actor,hits){
 const plan={team,key:"test-"+team,required:[1]},origin=Array.from({length:team},()=>[1000,1000]),after=origin.map(a=>a.slice());
 after[0][0]-=loss;
 const attr=team===1?{start:1000,end:1000-loss,ownActionLoss:actor===1?loss:0,opponentActionLoss:actor===2?loss:0,gained:0,ownActionLossEvents:actor===1&&loss?1:0,opponentActionLossEvents:actor===2&&loss?1:0}:null;
 const summary={version:1,team,player:damage(1,100),opponent:damage(hits,hits?loss:0),completeActionStream:true,hpAttribution:attr};
 const terminal={id:1,mapKey:plan.key,outcome:"win",evidence:{version:1,id:1,mapKey:plan.key,team,partial:false,initialClears:[],origin,current:after,events:[{kind:"stable",before:origin,after,added:[1],report:{cell:1,result:"youWon",summary}}]}};
 return [plan,terminal];
}
let n=0;function eq(a,b){n++;assert.strictEqual(a,b)}function ok(a){n++;assert.ok(a)}
for(let team of [1,2,3]){
 let x=api.estimate(...example(team,0,1,0),policy);ok(x.available);eq(x.score,1300);
}
for(let loss of [1,25,56,100,999,1000]){
 const own=api.estimate(...example(1,loss,1,0),policy),enemy=api.estimate(...example(1,loss,2,1),policy);
 ok(own.available&&enemy.available);ok(own.score>enemy.score||enemy.score===1);ok(own.score<=1300);ok(enemy.score>=1);
}
let x=api.estimate(...example(1,56,2,2),policy);ok(x.available);ok(x.score<api.estimate(...example(1,56,2,1),policy).score);
x=api.estimate(...example(2,56,2,1),policy);ok(x.available);eq(x.unattributedNetLoss,56);eq(x.maxHP,2000);eq(x.ownActionLoss,0);
for(let mutate of [
 t=>t.outcome="loss",t=>t.evidence.partial=true,t=>delete t.evidence.events[0].report,
 t=>t.evidence.events[0].added=[2],t=>t.evidence.events[0].report.summary.hpAttribution.start=2000,
 t=>t.evidence.events[0].report.summary.completeActionStream=false,t=>t.evidence.current=[[990,1000]],
 t=>t.evidence.events[0].report.cell=2
]){
 const [p,t]=example(1,56,2,1);mutate(t);x=api.estimate(p,t,policy);ok(!x.available);eq(x.score,null);
}
for(let bad of [{...policy,provenance:"original"},{...policy,cap:0},{...policy,enemyWeight:.1},{...policy,enemyPositiveEntryPenalty:-1}]){x=api.estimate(...example(1,56,2,1),bad);ok(!x.available)}
console.log("PASS explicit LOCAL-only score estimator:",n,"checks; unknown or incomplete evidence fails closed, no official formula or payouts.");
const actual=JSON.parse(fs.readFileSync(path.resolve(__dirname,"../qa/raid-v111-native-report-tier1-evidence.json"),"utf8"));
const actualTerminal=actual.snapshots["report-victory"].last;
const actualPlan={key:actualTerminal.mapKey,team:1,required:[1,15,18]};
x=api.estimate(actualPlan,actualTerminal,policy);ok(!x.available);eq(x.score,null);
console.log("PASS actual cross-build evidence with old missing report refused; no retroactively fabricated score.");
const actualFresh=JSON.parse(fs.readFileSync(path.resolve(__dirname,"../qa/raid-v111-native-report-fresh-evidence.json"),"utf8"));
const fresh=actualFresh.snapshots["report-fresh-victory"].last;
x=api.estimate({key:fresh.mapKey,team:1,required:[1,15,18]},fresh,policy);ok(x.available);ok(x.score>=1&&x.score<=1300);eq(x.ownActionLoss,53);eq(x.opponentActionLoss,3);
console.log("PASS native fresh repeat evidence with example LOCAL policy:",JSON.stringify(x));
