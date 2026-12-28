const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
let s=fs.readFileSync(path.resolve(__dirname,"../scripts/LocalRaidBattleReportEvidence.as"),"utf8");
s=s.replace(/package\s*\{\s*public\s+class\s+LocalRaidBattleReportEvidence\s*\{/,"").replace(/\}\s*\}\s*$/,"");
s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Number|int|Array|Object)=/g,",$1=").replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")').replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/catch\((\w+):Error\)/g,"catch($1)");
const api=vm.runInNewContext(s+"\n({summarize,validSummary})");
const state=hp=>[2,hp,100,0,0,0,4,0,0,-1,2,-3,"X"].join("_");
const seq=rows=>rows.map(state).join("");
const report={replay:"1-FW-S1_2-FW-T1_1-KI_2-SH_2-FW-D",
 status1:seq([100,90,70,80,80,-50]),status2:seq([500,400,400,400,400,400]),
 playerDamage:[{playerItemID:3,damage:100},{playerItemID:0,damage:0},{playerItemID:9,damage:-10}],
 opponentDamage:[{itemID:20,damage:20},{itemID:0,damage:0},{itemID:21,damage:130}]};
let n=0;function eq(a,b){n++;assert.strictEqual(a,b)}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
let r=api.summarize(report,1);ok(r.completeActionStream);ok(api.validSummary(r,1));
eq(r.opponent.positiveEntries,2);eq(r.opponent.rawPositiveDamage,150);eq(r.opponent.zeroEntries,1);
eq(r.player.negativeEntries,1);eq(r.player.rawHealing,10);
eq(r.hpAttribution.start,100);eq(r.hpAttribution.end,0);eq(r.hpAttribution.ownActionLoss,10);eq(r.hpAttribution.opponentActionLoss,100);
eq(r.hpAttribution.ownActionLossEvents,1);eq(r.hpAttribution.opponentActionLossEvents,2);eq(r.hpAttribution.gained,10);
for(let team of [2,3]){r=api.summarize(report,team);ok(r.completeActionStream);eq(r.hpAttribution,null);eq(r.opponent.rawPositiveDamage,150)}
for(let mut of [
 x=>x.status1=x.status1.slice(0,-1),x=>x.status2=seq([1,2,3]),x=>x.replay="1-SW-2",x=>x.replay="1-UNKNOWN",
 x=>x.replay=x.replay.replace("1-FW-S1","3-FW-S1"),x=>x.replay=x.replay.replace("1-FW-S1","1-FW"),
 x=>x.status1=x.status1.replace("-50","NaN"),x=>x.status1=x.status1.replace("100","01")]){
 let x=JSON.parse(JSON.stringify(report));mut(x);r=api.summarize(x,1);eq(r.completeActionStream,false);eq(r.hpAttribution,null);eq(r.opponent.rawPositiveDamage,150)
}
for(let mut of [x=>x.opponentDamage=[{itemID:-1,damage:5}],x=>x.opponentDamage=[{itemID:5,damage:"100"}],x=>x.playerDamage=null,x=>x.opponentDamage=[{itemID:2,damage:Infinity}]]){
 const x=JSON.parse(JSON.stringify(report));mut(x);bad(()=>api.summarize(x,1));
}
const team={...report,replay:"1-SW-2",status1:seq([20,900]),status2:seq([500,500])};r=api.summarize(team,2);ok(r.completeActionStream);eq(r.hpAttribution,null);
const zero={replay:"",status1:seq([100]),status2:seq([200]),playerDamage:[],opponentDamage:[]};r=api.summarize(zero,1);ok(r.completeActionStream);eq(r.hpAttribution.start,100);eq(r.hpAttribution.end,100);
for(let team of [1,2,3]){
 const x=api.summarize(report,team);ok(api.validSummary(x,team));
 const bad=JSON.parse(JSON.stringify(x));bad.opponent.positiveEntries=-1;ok(!api.validSummary(bad,team));
}
console.log("PASS staged native Raid report evidence:",n,"checks; raw reports and action timing, not official score or payout.");
