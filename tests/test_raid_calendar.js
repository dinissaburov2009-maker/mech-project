// Execute exact pure AS source translated to JS. No native runtime assertion.
const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
function translate(file,cls){
 let s=fs.readFileSync(path.resolve(__dirname,"../scripts/"+file+".as"),"utf8");
 s=s.replace(new RegExp("package\\s*\\{\\s*public\\s+class\\s+"+cls+"\\s*\\{"),"").replace(/\}\s*\}\s*$/,"");
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
 s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
 s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
 s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")');
 s=s.replace(/,(first|newBest):Boolean=/g,",$1=").replace(/,day:int=/g,",day=");
 return s;
}
const p=vm.runInNewContext(translate("LocalRaidProgress","LocalRaidProgress")+"\n({fresh,clone,valid,total,observe,canStart,reserve,finish})");
const c=vm.runInNewContext(translate("LocalRaidCalendar","LocalRaidCalendar")+"\n({locate,fresh,observe,locateAtAnchor,freshAtAnchor,observeAtAnchor})",{LocalRaidProgress:p,int:Math.trunc});
let n=0;function eq(a,b){n++;assert.strictEqual(a,b)}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
const D=86400000;
for(let anchor=20000;anchor<20007;anchor++){
 for(let day=0;day<35;day++){
  for(let offset of [0,1,1000,D-1001,D-1000,D-1]){
   const now=(anchor+day)*D+offset, q=c.locate(now,anchor);
   eq(q.week,Math.floor(day/7));eq(q.day,day%7);
   eq(q.playable,day%7<6);eq(q.nextDayMs,(anchor+day+1)*D);
   eq(q.secondsLeft,Math.ceil((D-offset)/1000));
  }
 }
}
// All six-day win/loss schedules, skipped days, restart and midnight rollover.
for(let mask=0;mask<64;mask++){
 const anchor=21000,at=d=>(anchor+d)*D;
 let s=c.fresh(at(0),anchor),tier=0,total=0;
 for(let d=0;d<6;d++){
  c.observe(s,at(d),anchor);eq(s.tier,tier);eq(s.day,d);
  if(mask&(1<<d)){
   let t=p.reserve(s,"test-map-"+tier);ok(t);ok(p.finish(s,t,true,100+d,true));total+=100+d;
   // Same day replay cannot advance tier or inflate score with a smaller score.
   t=p.reserve(s,"test-map-"+tier);ok(p.finish(s,t,true,1,true));eq(s.tier,tier);
   tier=Math.min(tier+1,5);
  }
  eq(p.total(s),total);s=p.clone(s);ok(p.valid(s));
 }
 c.observe(s,at(6),anchor);eq(s.day,6);ok(!p.canStart(s));eq(p.total(s),total);
 c.observe(s,at(4),anchor);eq(s.day,6);
 c.observe(s,at(7),anchor);eq(s.tier,0);eq(s.week,1);eq(s.archive[0].total,total);eq(p.total(s),0);
}
const anchor=22000,at=d=>(anchor+d)*D;
let s=c.fresh(at(0),anchor),t=p.reserve(s,"full-capture-test");
c.observe(s,at(7),anchor);eq(s.day,0);eq(s.clockWeek,1);eq(s.week,0);ok(!p.canStart(s));
s=p.clone(s);ok(p.finish(s,t,true,100,true));eq(s.week,1);eq(s.archive[0].total,100);eq(p.total(s),0);
eq(p.finish(s,t,true,100,true),null);
for(let x of [-1,NaN,Infinity,1.5,8640000000000001])bad(()=>c.locate(x,0));
for(let x of [-1,NaN,Infinity,1.5,100000001])bad(()=>c.locate(at(0),x));
bad(()=>c.locate(at(0)-1,anchor));eq(c.locate(at(0),anchor).day,0);
// Original timestamp is evidence for a non-midnight reset, not proof of
// the universal week anchor. Explicit sample chosen from reported day5.
const capturedReset=1797928569000,capturedNow=1797934309000,explicitAnchor=capturedReset-4*D;
let q=c.locateAtAnchor(capturedNow,explicitAnchor);eq(q.day,4);eq(q.secondsLeft,80660);
eq(q.nextDayMs,capturedReset+D);
for(let start of [0,1,1234567,explicitAnchor]){
 for(let day=0;day<14;day++)for(let offset of [0,1,D-1000,D-1]){
  const r=c.locateAtAnchor(start+day*D+offset,start);
  eq(r.week,Math.floor(day/7));eq(r.day,day%7);eq(r.secondsLeft,Math.ceil((D-offset)/1000));
 }
}
s=c.freshAtAnchor(explicitAnchor,explicitAnchor);
t=p.reserve(s,"test-offset");c.observeAtAnchor(s,explicitAnchor+D,explicitAnchor);eq(s.day,0);eq(s.clockDay,1);
ok(p.finish(s,t,true,100,true));eq(s.day,1);eq(s.tier,1);
c.observeAtAnchor(s,explicitAnchor+6*D,explicitAnchor);ok(!p.canStart(s));
c.observeAtAnchor(s,explicitAnchor+7*D,explicitAnchor);eq(s.week,1);eq(s.archive[0].total,100);eq(p.total(s),0);
bad(()=>c.locateAtAnchor(explicitAnchor-1,explicitAnchor));bad(()=>c.locateAtAnchor(0,NaN));
console.log("PASS staged Raid UTC calendar:",n,"checks; no original weekly anchor, score or payout asserted.");
