// Public-video-derived candidate tests. Actual public catalog resolver + detached
// AS3 source translation; no private capture, profile, engine or payout.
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
const os=require("os"),cp=require("child_process");
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),"raid-public-review-"));
try {
 const outPath=process.argv[2]||path.join(tmp,"candidate-public.json");
 if(!process.argv[2]) cp.execFileSync("python3",[path.join(root,"scripts/raid_native_candidate_review.py"),"--output",outPath],{stdio:"inherit"});
 const results=JSON.parse(fs.readFileSync(outPath,"utf8"));
 assert.strictEqual(results.length,2);
 const expectations={"R1-T5-1-2024":{key:"visual-v1:1900001051:f8ee49f9",cells:[6,8,10,18],theme:5},"R1-T6-1-2023":{key:"visual-v1:1900001061:29dbec22",cells:[3,12,14,23],theme:6}};
 for(const row of results){
  const c=row.candidate,x=expectations[c.recordID];assert.ok(x);assert.strictEqual(c.key,x.key);assert.strictEqual(row.expectedKey,x.key);assert.strictEqual(api.keyFor(c),x.key);assert.strictEqual(row.activationAllowed,false);
  const before=JSON.stringify(row);const result=api.preview(c,row.itemsDB,row.mapCodes,x.key,{467:true,468:true});
  assert.strictEqual(result.activatable,false);assert.strictEqual(result.plan.activatable,false);assert.strictEqual(result.plan.captureEquivalent,false);
  assert.strictEqual(result.plan.key,x.key);assert.notStrictEqual(result.plan.nativeShapeKey,x.key);assert.strictEqual(result.plan.team,1);assert.strictEqual(result.plan.theme,x.theme);assert.deepStrictEqual(Array.from(result.plan.required),x.cells);
  for(const obs of row.review){const enc=planApi.encounter(result.plan,obs.cell,{TK:"tank",ME:"mech",BS:"boss"}[obs.role]);assert.ok(enc);const inv=planApi.inventoryRows(enc);assert.deepStrictEqual(Array.from(inv).map(p=>[p.item]),obs.parts.map(p=>[p.installed]));}
  assert.strictEqual(JSON.stringify(row),before);
  const changed=clone(c);changed.rosters[0].members[0].target.hp++;assert.throws(()=>api.preview(changed,row.itemsDB,row.mapCodes,x.key,{}));
  const wrong=clone(c);wrong.multiplier=1;assert.throws(()=>api.preview(wrong,row.itemsDB,row.mapCodes,x.key,{}));
  const blocked={};blocked[c.raidID]=true;assert.throws(()=>api.preview(c,row.itemsDB,row.mapCodes,x.key,blocked));
  assert.throws(()=>api.preview(c,row.itemsDB,row.mapCodes,"visual-v1:foreign",{}));
 }
 console.log("PASS actual public R1 T5/T6 detached native plan and crosswalk: 8 exact HUD projections, native-shaped group inventory rows, distinct pinned visual IDs, no activation or save writes.");
} finally {fs.rmSync(tmp,{recursive:true,force:true});}
