// Execute translated production AS3 pure ledger; syntax separately compiled by Flex.
// There is no native completion/score/wallet integration in this staged file.
const fs=require("fs"),assert=require("assert"),vm=require("vm");
const path=require("path");
let s=fs.readFileSync(path.resolve(__dirname,"../scripts/LocalRaidProgress.as"),"utf8");
s=s.replace(/package\s*\{\s*public\s+class\s+LocalRaidProgress\s*\{/,"").replace(/\}\s*\}\s*$/,"");
s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")');
s=s.replace(/,(first|newBest):Boolean=/g,",$1=");
const api=vm.runInNewContext(s+"\n({fresh,clone,valid,total,observe,canStart,reserve,finish})");
let checks=0;function ok(x,msg){checks++; assert.ok(x,msg);}function eq(a,b){checks++;assert.strictEqual(a,b);}
function start(st){const t=api.reserve(st,"captured-full-test");ok(t);ok(api.valid(st));return t;}
function result(st,t,won,score,proof=true){const x=api.finish(st,t,won,score,proof);ok(x);ok(api.valid(st));return x;}
function win(st,n=100){return result(st,start(st),true,n);}
function roundtrip(st){const copy=api.clone(st);ok(api.valid(copy));eq(JSON.stringify(copy),JSON.stringify(st));return copy;}
let a=api.fresh(10,0);ok(api.valid(a));eq(a.tier,0);
let t=start(a);eq(api.reserve(a,"duplicate"),null);eq(api.finish(a,t,true,100,false),null);
eq(api.finish(a,{...t,mapKey:"ghost"},true,100,true),null);
eq(api.finish(a,t,true,0,true),null);eq(api.finish(a,t,true,1000001,true),null);
eq(api.finish(a,t,true,1.5,true),null);
let r=result(a,t,true,1300);ok(r.firstClear);ok(r.newBest);eq(r.total,1300);eq(api.finish(a,t,true,1300,true),null);
eq(a.tier,0);eq(a.day,0);r=win(a,1200);ok(!r.firstClear&&!r.newBest);eq(api.total(a),1300);
r=win(a,1400);ok(!r.firstClear&&r.newBest);eq(api.total(a),1400);
t=start(a);r=result(a,t,false,0);ok(!r.firstClear);eq(api.total(a),1400);
api.observe(a,10,1);eq(a.tier,1);eq(a.day,1);eq(api.total(a),1400);
api.observe(a,10,0);eq(a.day,1);eq(a.tier,1);api.observe(a,10,4);eq(a.tier,1);eq(a.day,4);
r=win(a,1800);eq(r.total,3200);api.observe(a,10,5);eq(a.tier,2);api.observe(a,10,6);eq(api.canStart(a),false);
api.observe(a,11,0);eq(a.tier,0);eq(a.archive[0].total,3200);eq(api.total(a),0);ok(api.valid(a));
// Pin native attempt on day and week boundaries. Reload during pin.
a=api.fresh(20,0);t=start(a);a=roundtrip(a);api.observe(a,20,1);
eq(a.day,0);eq(a.clockDay,1);eq(api.reserve(a,"new"),null);
r=result(a,t,true,1300);eq(r.day,0);eq(a.day,1);eq(a.tier,1);
a=api.fresh(20,5);t=start(a);api.observe(a,21,0);eq(a.week,20);eq(a.clockWeek,21);
r=result(a,t,true,1300);eq(r.week,20);eq(a.week,21);eq(a.archive[0].total,1300);eq(api.total(a),0);
eq(api.finish(a,t,true,1300,true),null);ok(api.valid(a));
// All 64 possible daily win schedules, missing days and unlimited replays.
for(let mask=0;mask<64;mask++){
 a=api.fresh(30,0);let expectedTier=0,score=0,wonPrevious=false;
 for(let d=0;d<6;d++){
  api.observe(a,30,d);
  if(wonPrevious)expectedTier=Math.min(5,expectedTier+1);
  eq(a.tier,expectedTier);
  wonPrevious=Boolean(mask&(1<<d));
  if(wonPrevious){r=win(a,1000+d);score+=1000+d;ok(r.firstClear);r=win(a,1);ok(!r.firstClear&&!r.newBest)}
  else {t=start(a);result(a,t,false,0);}
  eq(api.total(a),score);a=roundtrip(a);
 }
 api.observe(a,30,6);ok(!api.canStart(a));
 api.observe(a,31,0);eq(api.total(a),0);eq(a.archive[0].total,score);ok(api.valid(a));
}
// Corrupt states rejected. No implicit reconstruction/wiping.
for (const mutate of [
 x=>x.best[0]=null,x=>x.best[0]="10",x=>x.tier=5,x=>x.wonDay[5]=0,
 x=>delete x.pending,x=>x.clockDay=-1,x=>x.lastSettled=12,x=>x.archive.push({week:50,total:1,best:[0,0,0,0,0,0]})
]){a=api.fresh(50,5);mutate(a);ok(!api.valid(a));ok(!api.canStart(a));}
a=api.fresh(100,0);
for(let w=100;w<107;w++){api.observe(a,w,0);win(a,100+w);}
eq(a.archive.length,4);eq(a.archive[0].week,102);eq(a.archive[3].week,105);ok(api.valid(a));
console.log("PASS staged pure raid ledger:",checks,"translated-source checks, 64 six-day schedules; no native economy or score formula asserted.");
