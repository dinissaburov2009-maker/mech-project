const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
function trans(file){
 let s=fs.readFileSync(path.resolve(__dirname,"../scripts/"+file+".as"),"utf8");
 s=s.replace(new RegExp("package\\s*\\{\\s*public\\s+class\\s+"+file+"\\s*\\{"),"").replace(/\}\s*\}\s*$/,"");
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
 s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
 s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
 s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Number|int|Boolean|Array|Object)=/g,",$1=").replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")').replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/catch\((\w+):Error\)/g,"catch($1)").replace(/\bint\(/g,"Math.trunc(");
 return s;
}
function api(file,methods,context={}){return vm.runInNewContext(trans(file)+"\n({"+methods+"})",context)}
const p=api("LocalRaidProgress","fresh,clone,valid,total,observe,canStart,reserve,finish");
const cal=api("LocalRaidCalendar","locateAtAnchor,freshAtAnchor,observeAtAnchor",{LocalRaidProgress:p});
const reports=api("LocalRaidBattleReportEvidence","summarize,validSummary");
const scorer=api("LocalRaidScoreEstimator","estimate,validPolicy",{LocalRaidBattleReportEvidence:reports});
const w=api("LocalRaidWeeklyDraft","validRotation,fresh,valid,observe,reserve,finish",{LocalRaidCalendar:cal,LocalRaidProgress:p,LocalRaidScoreEstimator:scorer});
const D=86400000,anchor=1797928569000;
const policy={provenance:"local-estimate",cap:1300,ownWeight:.25,enemyWeight:1,unknownWeight:1,enemyPositiveEntryPenalty:30};
const maps=Array.from({length:6},(_,tier)=>({tier,key:"test-"+tier,team:1,required:[tier+1],provenance:"original-capture",policy:{...policy,cap:1300+tier*100}}));
const rot={version:1,id:"synthetic-test",allowApproximate:false,maps};
let n=0;function eq(a,b){n++;assert.strictEqual(a,b)}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
const status=hp=>[2,hp,100,0,0,0,4,0,0,0,0,0,"X"].join("_");
function terminal(t,m,loss=0,report=true){
 const before=[[1000,1000]],after=[[1000-loss,1000]],summary=reports.summarize({replay:"2-FW-S1",status1:status(1000)+status(1000-loss),status2:status(500)+status(500),playerDamage:[],opponentDamage:[{itemID:20,damage:loss}]},1);
 const event={kind:"stable",before,after,added:[m.required[0]]};
 if(report)event.report={cell:m.required[0],result:"youWon",summary};
 return {id:t.id,mapKey:t.mapKey,scope:"weekly-local",rotationId:"synthetic-test",week:t.week,day:t.day,tier:t.tier,outcome:"win",evidence:{version:1,id:t.id,mapKey:t.mapKey,team:m.team,partial:false,initialClears:[],origin:before,current:after,events:[event]}};
}
ok(w.validRotation(rot));let s=w.fresh(anchor,anchor,rot);ok(w.valid(s));eq(s.progress.tier,0);
let frozen=JSON.stringify(s),a=w.reserve(s,anchor);eq(JSON.stringify(s),frozen);ok(a.ticket);ok(w.valid(a.state));
eq(w.reserve(a.state,anchor).ticket,null);
eq(w.finish(a.state,a.ticket,terminal(a.ticket,a.map),false),null);
for(let mutate of [x=>delete x.scope,x=>x.week++,x=>x.rotationId="foreign",x=>x.tier++]){let tt=terminal(a.ticket,a.map);mutate(tt);eq(w.finish(a.state,a.ticket,tt,true),null)}
let changed=JSON.parse(JSON.stringify(a.state));changed.attempt.map=Object.fromEntries(Object.entries(changed.attempt.map).reverse());changed.attempt.map.policy=Object.fromEntries(Object.entries(changed.attempt.map.policy).reverse());ok(w.valid(changed));
let v=w.finish(a.state,a.ticket,terminal(a.ticket,a.map,0,false),true);ok(v);eq(v.result.scored,false);eq(v.result.outcome,"win");eq(v.state.progress.best[0],0);
eq(v.state.progress.pending,null);s=v.state;a=w.reserve(s,anchor);
v=w.finish(a.state,a.ticket,terminal(a.ticket,a.map),true);ok(v.result.scored);eq(v.result.score,1300);eq(v.state.progress.best[0],1300);
eq(w.finish(v.state,a.ticket,terminal(a.ticket,a.map),true),null);
s=v.state;a=w.reserve(s,anchor);v=w.finish(a.state,a.ticket,terminal(a.ticket,a.map,57),true);ok(v.result.score<1300);eq(v.state.progress.best[0],1300);
s=w.observe(v.state,anchor+D);eq(s.progress.tier,1);
for(let tier=1;tier<6;tier++){a=w.reserve(s,anchor+tier*D);ok(a.ticket);eq(a.ticket.tier,tier);v=w.finish(a.state,a.ticket,terminal(a.ticket,a.map),true);ok(v.result.scored);s=w.observe(v.state,anchor+(tier+1)*D);}
eq(s.progress.day,6);eq(w.reserve(s,anchor+6*D).ticket,null);eq(p.total(s.progress),1300+1400+1500+1600+1700+1800);
s=w.observe(s,anchor+7*D);eq(s.progress.week,1);eq(s.progress.tier,0);eq(s.progress.archive[0].total,9300);
let missing=JSON.parse(JSON.stringify(rot));missing.maps[1]=null;s=w.fresh(anchor,anchor,missing);a=w.reserve(s,anchor);s=w.finish(a.state,a.ticket,terminal(a.ticket,a.map),true).state;
const blocked=w.reserve(s,anchor+D);eq(blocked.ticket,null);eq(blocked.why,"Original or approved local map unavailable");
let approx=JSON.parse(JSON.stringify(rot));approx.maps[1].provenance="local-approx";ok(!w.validRotation(approx));approx.allowApproximate=true;ok(w.validRotation(approx));
let noPolicy=JSON.parse(JSON.stringify(rot));noPolicy.maps[0].policy=null;s=w.fresh(anchor,anchor,noPolicy);eq(w.reserve(s,anchor).ticket,null);
s=w.fresh(anchor,anchor,rot);a=w.reserve(s,anchor);let pin=w.observe(a.state,anchor+7*D);eq(pin.progress.week,0);eq(pin.progress.clockWeek,1);
v=w.finish(pin,a.ticket,terminal(a.ticket,a.map),true);eq(v.state.progress.week,1);eq(v.state.progress.archive[0].total,1300);eq(w.finish(v.state,a.ticket,terminal(a.ticket,a.map),true),null);
let forged=JSON.parse(JSON.stringify(a.state));forged.attempt.map.policy.cap=9999;ok(!w.valid(forged));bad(()=>w.observe(forged,anchor));
s=w.fresh(anchor,anchor,rot);a=w.reserve(s,anchor);let loss={...terminal(a.ticket,a.map),outcome:"loss",evidence:null};
v=w.finish(a.state,a.ticket,loss,false);ok(v);eq(v.result.scored,false);eq(v.state.progress.pending,null);
console.log("PASS staged weekly local transaction:",n,"checks; unknown maps/policies locked, six-day win + best + rollover, unscored/duplicate isolation, no wallet or native hook.");
for(let mask=0;mask<64;mask++){
 let ss=w.fresh(anchor,anchor,rot),expectedTier=0,total=0;
 for(let day=0;day<6;day++){
  let a=w.reserve(ss,anchor+day*D);ok(a.ticket);eq(a.ticket.tier,expectedTier);
  let t=terminal(a.ticket,a.map);const won=Boolean(mask&(1<<day));
  if(!won){t.outcome="abort";t.evidence=null}
  let v=w.finish(a.state,a.ticket,t,won);ok(v);eq(v.result.scored,won);
  if(won){total+=1300+expectedTier*100;expectedTier=Math.min(expectedTier+1,5)}
  ss=JSON.parse(JSON.stringify(v.state));ok(w.valid(ss));eq(p.total(ss.progress),total);
 }
 ss=w.observe(ss,anchor+6*D);eq(w.reserve(ss,anchor+6*D).ticket,null);
 ss=w.observe(ss,anchor+7*D);eq(ss.progress.archive[0].total,total);eq(ss.progress.tier,0);
}
console.log("PASS all 64 six-day scored/aborted schedules:",n,"total assertions.");
