// Execute translated production AS3 with exact captured, mapped raid record.
// This is an isolated source test, not a native full-map run.
const fs=require("fs"),assert=require("assert"),vm=require("vm"),cp=require("child_process"),path=require("path");
const root=path.resolve(__dirname,"..");
const capture=JSON.parse(cp.execFileSync("python",["-c","import sys,json;sys.path.insert(0,'scripts');import offline_raid;print(json.dumps(offline_raid.data()))"],{cwd:root,encoding:"utf8"}));
let s=fs.readFileSync(path.join(root,"scripts/LocalRaidMapPlan.as"),"utf8");
s=s.replace(/package\s*\{\s*public\s+class\s+LocalRaidMapPlan\s*\{/,"").replace(/\}\s*\}\s*$/,"");
s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Object|Array|String|Number|int)=/g,",$1=").replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")');
s=s.replace(".sort(Array.NUMERIC)",".sort((a,b)=>a-b)").replace(/\bint\(/g,"Number(");
const api=vm.runInNewContext(s+"\n({build,encounter,proof,inventoryRows})");
const plan=api.build(capture);
const json=o=>JSON.parse(JSON.stringify(o));
assert.deepStrictEqual(json(plan.required),[2,4,6,24,26]);
assert.strictEqual(plan.rows,6);assert.strictEqual(plan.columns,7);assert.strictEqual(plan.start,39);
assert.strictEqual(plan.team,2);
assert(plan.key.length<=128);
const count={mech:0,tank:0,boss:0};
for (const [pos,type] of [[2,"mech"],[6,"mech"],[24,"tank"],[26,"tank"],[4,"boss"]]){
 let e=api.encounter(plan,pos,type);assert(e);count[type]++;
 assert.strictEqual(e.members.length,2);
 const a=api.inventoryRows(e);assert.strictEqual(a.length,e.members[0].length+e.members[1].length);
 for(const member of [1,2]){assert(a.some(x=>x.mech===member&&x.type==="leg"));assert(a.some(x=>x.mech===member&&x.type==="torso"))}
 assert.strictEqual(api.encounter(plan,pos,"jeep"),null);
}
assert.deepStrictEqual(count,{mech:2,tank:2,boss:1});
assert.strictEqual(api.encounter(plan,39,"mech"),null);
let e=api.encounter(plan,4,"boss"),rows=api.inventoryRows(e);
assert(rows.some(x=>x.item===1159&&x.type==="perk"&&x.equipment===0));
e.members[0][0].item=1;assert.notStrictEqual(api.encounter(plan,4,"boss").members[0][0].item,1);
const ticket={mapKey:plan.key,tier:3,missionID:100001,id:1,week:20,day:3};
const profile={missionID:100001,currentStoryID:2,mission_layout:plan.layout,mission_rows:6,mission_columns:7,mission_themeID:4,mission_startingPosition:39,mission_progress:[2,4,6,24,26,10]};
assert(api.proof(plan,ticket,profile,5,0));
for(const [k,v] of Object.entries({missionID:99,currentStoryID:0,mission_layout:"wrong",mission_rows:5,mission_columns:6,mission_themeID:1,mission_startingPosition:38,mission_progress:[2,4,6,24]}))
 assert(!api.proof(plan,ticket,{...profile,[k]:v},5,0),k);
for(const [k,v] of Object.entries({mapKey:"other",tier:0,missionID:10,id:0,week:-1,day:6}))
 assert(!api.proof(plan,{...ticket,[k]:v},profile,5,0),k);
assert(!api.proof(plan,ticket,profile,4,0));assert(!api.proof(plan,ticket,profile,5,1));
for(const mutate of [
 x=>x.mapLayout.layout.layout+="|M1_24",x=>x.mapLayout.layout.startLocation=4,
 x=>x.rosters[1].mapCount=3,x=>x.rosters[3].members[0][0].item=0,
 x=>x.rosters[3].members[0].push(x.rosters[3].members[0][0]),x=>x.rosters.splice(3,1)
]){
 const c=json(capture);mutate(c);assert.throws(()=>api.build(c));
}
const c468=JSON.parse(cp.execFileSync("python",["scripts/raid468_reference.py"],{cwd:root,encoding:"utf8"}));
const p468=api.build(c468);
assert.deepStrictEqual(json(p468.required),[1,15,18]);
assert.strictEqual(p468.team,1);assert.strictEqual(p468.tier,0);
assert.strictEqual(p468.rows,5);assert.strictEqual(p468.columns,5);assert.strictEqual(p468.start,23);
for(const [pos,type] of [[1,"boss"],[15,"mech"],[18,"jeep"]]){
 const e=api.encounter(p468,pos,type);
 assert(e);assert.strictEqual(e.members.length,1);assert(api.inventoryRows(e).every(x=>x.mech===1));
}
assert(api.inventoryRows(api.encounter(p468,1,"boss")).some(x=>x.type==="perk"&&x.item===1159));
assert.strictEqual(api.encounter(p468,18,"tank"),null);
assert(!api.proof(p468,ticket,profile,5,0));
const t468={mapKey:p468.key,tier:0,missionID:100002,id:2,week:21,day:0};
const profile468={missionID:100002,currentStoryID:2,mission_layout:p468.layout,mission_rows:5,mission_columns:5,mission_themeID:1,mission_startingPosition:23,mission_progress:[1,15,18]};
assert(api.proof(p468,t468,profile468,3,0));assert(!api.proof(p468,t468,{...profile468,mission_progress:[1,15]},3,0));
console.log("PASS exact captures 467/468: 5+3 unique hostile cells, 2v2/1v1 enemy rosters and native inventory slot plan; rejects partial/foreign map proof. No native activation.");
