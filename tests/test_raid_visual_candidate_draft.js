// Synthetic fixtures only. Translate actual source into JS; no profile,
// captured inventory, native engine, or server state used.
const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
const root=path.resolve(__dirname,"..");
const planSource=fs.existsSync(path.join(root,"scripts/LocalRaidMapPlan.as")) ? path.join(root,"scripts/LocalRaidMapPlan.as") : path.join(root,"../candidate-gate/scripts/LocalRaidMapPlan.as");
const reviewSource=path.join(root,"scripts/LocalRaidVisualCandidateDraft.as");
function translate(file,cls,names,env={}){
 let s=fs.readFileSync(file,"utf8");
 s=s.replace(new RegExp("package\\s*\\{\\s*public\\s+class\\s+"+cls+"\\s*\\{"),"").replace(/\}\s*\}\s*$/,"");
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
 s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
 s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
 s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Object|Array|String|Number|int|uint|Boolean)=/g,",$1=");
 s=s.replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")');
 s=s.replace(".sort(Array.NUMERIC)",".sort((a,b)=>a-b)").replace(/\bint\(/g,"Math.trunc(").replace(/\buint\(/g,"toUint(");
 return vm.runInNewContext(s+"\n({"+names.join(",")+"})",{toUint:x=>x>>>0,...env});
}
const planApi=translate(planSource,"LocalRaidMapPlan",["build","encounter","inventoryRows"]);
const api=translate(reviewSource,"LocalRaidVisualCandidateDraft",["preview","keyFor"],{LocalRaidMapPlan:planApi});
const clone=x=>JSON.parse(JSON.stringify(x));
const item=(itemID,type,hp=0,e=0,h=0,er=0,hr=0,pr=0)=>({
 itemID,type,weight:1,HPBase:hp,energyBase:e,heatBase:h,resist3:er,resist2:hr,resist1:pr
});
const items={31:item(31,"torso",100,20,30,1,2,3),32:item(32,"leg",10,999,999,4,5,6),
 33:item(33,"module",20,5,7,1,0,2),34:item(34,"sideWeapon",99,99,99,99,99,99),
 35:item(35,"torso",90,30,40,3,1,4),36:item(36,"drone")};
const codes={B1:{type:"mech"},M1:{type:"mech"},X1:{type:"regularBlock"},XX:{type:"invisibleBlock"}};
const part=(slot,id,weapon=false)=>({slot,item:id,color:0,colorEvidence:"unknown",weaponEvidence:weapon?"candidate-unverified":"not-applicable"});
const member=(body=31)=>({parts:[part("torso",body),part("leg",32),part("module1",33),part("sideWeapon1",34,true)],
 target:body===31?{hp:260,energy:50,heat:74,resistanceEHP:[6,7,11]}:{hp:240,energy:70,heat:94,resistanceEHP:[8,6,12]}});
const candidate=()=>{
 let c={provenance:"video-derived-candidate",version:1,raidID:1900000010,recordID:"R1-T5-2-2024",currentLevel:4,mechsPerPlayer:2,
   multiplier:2,multiplierEvidence:"hypothesis",mapLayout:{themeID:2,layout:{rows:3,columns:3,startLocation:8,
   layout:"B1_1|M1_3_6|X1_2|XX_7_9"}},rosters:[{type:"BS",mapCount:1,members:[member(),member(35)]},
   {type:"ME",mapCount:2,members:[member(),member(35)]}]};
 c.key=api.keyFor(c);return c;
};
const mk=()=>candidate(),valid=mk(),validKey=valid.key;
assert(/^visual-v1:1900000010:[0-9a-f]{8}$/.test(validKey));
const oldCapture=(raidID,level)=>({raidID,currentLevel:level,mechsPerPlayer:1,mapLayout:{themeID:1,layout:{rows:3,columns:3,startLocation:8,layout:"B1_1"}},
 rosters:[{type:"BS",mapCount:1,members:[[{slot:"torso",item:31,original:31,color:0},{slot:"leg",item:32,original:32,color:0}]]}]});
// These are synthetic exact-capture-shaped records (not private capture rows).
const old1=oldCapture(468,0),old2=oldCapture(467,3),oldBefore=[old1,old2].map(c=>JSON.stringify(planApi.build(c)));
const occupied={467:"capture",468:"capture"};
const snapshot=JSON.stringify([valid,items,codes,occupied,old1,old2]);
const out=api.preview(valid,items,codes,validKey,occupied);
assert.strictEqual(out.activatable,false);assert.strictEqual(out.plan.activatable,false);
assert.strictEqual(out.plan.provenance,"video-derived-candidate");assert.strictEqual(out.plan.visualKey,validKey);
assert.strictEqual(out.plan.key,validKey);assert.notStrictEqual(out.plan.nativeShapeKey,validKey);assert.strictEqual(out.plan.captureEquivalent,false);assert.strictEqual(out.plan.recordID,"R1-T5-2-2024");
assert.strictEqual(out.plan.required.join(","),"1,3,6");assert.strictEqual(out.plan.team,2);
assert.strictEqual(out.weaponIdentity,"unverified");
assert.strictEqual(out.plan.tiles[1].members.length,2);
assert.strictEqual(JSON.stringify([valid,items,codes,occupied,old1,old2]),snapshot);
out.plan.tiles[1].members[0][0].item=999;
assert.strictEqual(valid.rosters[0].members[0].parts[0].item,31);
assert.strictEqual(items[31].itemID,31);
assert.deepStrictEqual([old1,old2].map(c=>JSON.stringify(planApi.build(c))),oldBefore);
function rejects(mut,opts={}){
 const c=mk(),db=clone(items),map=clone(codes),ids=clone(occupied);
 mut(c,db,map,ids);
 if(opts.rekey)c.key=api.keyFor(c);
 const expect=opts.foreign?"foreign":opts.rekey?c.key:validKey;
 const before=JSON.stringify([c,db,map,ids]);
 assert.throws(()=>api.preview(c,db,map,expect,ids),opts.error);
 assert.strictEqual(JSON.stringify([c,db,map,ids]),before);
}
for(const fail of [
 c=>c.provenance="capture",
 c=>c.version=0,
 c=>c.raidID=467,
 c=>c.recordID="R1-T6-2-2024",
 c=>c.recordID="R1-T5-1-2024",
 c=>c.recordID="capture-468",
 c=>c.raidID=468,
 c=>c.raidID=1901000000,
 (c,db,map,ids)=>ids[c.raidID]="unrelated",
 c=>c.multiplier=1,
 c=>c.multiplier=Infinity,
 c=>c.multiplierEvidence="known",
 (c,db)=>delete db[31],
 (c,db)=>db[31].itemID=21,
 (c,db)=>db[31].type="leg",
 (c,db)=>db[31].HPBase=0,
 c=>c.rosters[0].members[0].target.hp++,
 c=>c.rosters[0].members[0].target.resistanceEHP[0]++,
 c=>c.rosters[0].members[0].parts[0].item=35,
 c=>c.rosters[0].members[0].parts.push(part("module1",33)),
 c=>c.rosters[0].members[0].parts.shift(),
 c=>c.rosters[0].members[0].parts.pop(),
 c=>c.rosters[0].members[0].parts[3].weaponEvidence="confirmed",
 c=>c.rosters[0].members[0].parts[0].color=1,
 c=>c.rosters[0].members[0].parts[0].original=31,
 c=>c.rosters[0].members.pop(),
 c=>c.rosters.pop(),
 c=>c.rosters[0].mapCount=2,
 c=>c.mapLayout.layout.startLocation=1,
 c=>c.mapLayout.layout.layout="B1_1|M1_3_6|X1_2|XX_4_5_7_9",
 c=>c.mapLayout.layout.layout="B1_1|M1_3_6|Q1_2|XX_7_9",
 (c,db,map)=>delete map.X1
]) rejects(fail);
// Even recalculating a key is not authorisation if caller pins another key.
rejects(c=>c.rosters[0].members[0].parts[0].colorEvidence="candidate");
rejects(()=>{}, {foreign:true});
rejects(c=>c.rosters[0].members[0].target.hp++,{rekey:true});
rejects(c=>c.rosters.pop(),{rekey:true});
rejects(c=>c.multiplier=1,{rekey:true});
assert.throws(()=>api.preview(old1,items,codes,validKey,occupied));
assert.throws(()=>api.preview(old2,items,codes,validKey,occupied));
assert.deepStrictEqual([old1,old2].map(c=>JSON.stringify(planApi.build(c))),oldBefore);
console.log("PASS visual candidate preview: synthetic 2-mech native plan, exact target projection, provenance/key/ID/scale guards, role coverage, native slot and map checks, isolated no writes.");
