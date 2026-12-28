// Public-video-derived candidate tests. Actual public catalog resolver + detached
// AS3 source translation; no private capture, profile, engine or payout.
const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
const root=path.resolve(__dirname,"..");
const planSource=fs.existsSync(path.join(root,"scripts/LocalRaidMapPlan.as")) ? path.join(root,"scripts/LocalRaidMapPlan.as") : path.join(root,"../candidate-gate/scripts/LocalRaidMapPlan.as");
const nativeSource=fs.existsSync(path.join(root,"scripts/LocalRaidNativeDraft.as")) ? path.join(root,"scripts/LocalRaidNativeDraft.as") : path.join(root,"../candidate-gate/scripts/LocalRaidNativeDraft.as");
const reviewSource=fs.existsSync(path.join(root,"scripts/LocalRaidVisualCandidateDraft.as")) ? path.join(root,"scripts/LocalRaidVisualCandidateDraft.as") : path.join(root,"../candidate-gate-review/scripts/LocalRaidVisualCandidateDraft.as");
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
const native=translate(nativeSource,"LocalRaidNativeDraft",["inventoryForActiveEncounter"],{LocalRaidMapPlan:planApi});
const bridge=translate(path.join(root,"scripts/LocalRaidCandidateOpponentPreview.as"),"LocalRaidCandidateOpponentPreview",["inventory"],{LocalRaidVisualCandidateDraft:api,LocalRaidNativeDraft:native});
const os=require("os"),cp=require("child_process");const tmp=fs.mkdtempSync(path.join(os.tmpdir(),"raid-candidate-opponent-preview-"));
try {
 const outPath=process.argv[2]||path.join(tmp,"candidate-public.json");
 if(!process.argv[2]) cp.execFileSync("python3",[path.join(root,"scripts/raid_r1_t2_t3_candidate_review.py"),"--output",outPath],{stdio:"inherit"});
 const results=JSON.parse(fs.readFileSync(outPath,"utf8"));let tested=0;
 function fixture(row,position,type){
  const plan=api.preview(row.candidate,row.itemsDB,row.mapCodes,row.expectedKey,{467:true,468:true}).plan;
  const t={scope:"visual-candidate-preview",id:1,week:0,day:0,tier:plan.tier,mapKey:plan.key,missionID:1000000001};
  const dm={LOCAL_PLAYER_ID:100,LOCAL_OPPONENT_ID:200,player1PlayerID:100,player2PlayerID:200,gameType:2,battleType:"mission",battleSubType:type,battleMechsPerPlayer:plan.team,
   myProfile:{missionID:t.missionID,currentStoryID:2,mission_layout:plan.layout,mission_rows:plan.rows,mission_columns:plan.columns,mission_themeID:plan.theme,mission_startingPosition:plan.start,mission_mechStats:[{}],mission_progress:[]},
   raidData:{isRaidInProgress:()=>true,currentLevel:plan.tier,mechsPerPlayer:plan.team,layout:plan.layout,themeID:plan.theme},guestSharedObject:{data:{profile:{missionID:0},wallet:{gold:123,tokens:456}}},
   mission_battleRow:Math.floor((position-1)/plan.columns)+1,mission_battleColumn:(position-1)%plan.columns+1,itemsDB:row.itemsDB,computerDifficultyMultiplier:17};
  return {dm,t,plan};
 }
 for(const row of results){
  for(const group of row.review) for(const cell of group.cells){
   const obs={...group,cell};
   assert.strictEqual(group.not_capture_equivalent,true);
   for(let i=0;i<6;i++) if(group.observed_hud[i]!==null) assert.strictEqual(group.candidate_hud[i],group.observed_hud[i]);
   const type={TK:"tank",ME:"mech",BS:"boss"}[obs.role], f=fixture(row,obs.cell,type);
   const before=JSON.stringify(f.dm);const out=bridge.inventory(row.candidate,row.itemsDB,row.mapCodes,row.expectedKey,{467:true,468:true},f.dm,f.t,obs.cell,type);
   assert.strictEqual(out.activatable,false);assert.strictEqual(out.previewOnly,true);assert.strictEqual(out.claimable,false);assert.strictEqual(out.multiplier,1.5);assert.strictEqual(out.multiplierEvidence,"hypothesis");assert.strictEqual(out.missionID,f.t.missionID);
   assert.strictEqual(out.nextID,obs.parts.length+1);assert.deepStrictEqual(Object.values(out.inventory).map(p=>p.itemID),obs.parts.map(p=>p.installed));
   assert.strictEqual(JSON.stringify(f.dm),before);assert.strictEqual(f.dm.computerDifficultyMultiplier,17);
   // Existing native capture-compatible draft stays multiplier1; preview never
   // overrides caller state or changes the existing native method.
   const base=native.inventoryForActiveEncounter(f.dm,f.plan,f.t,obs.cell,type);assert.strictEqual(base.multiplier,1);assert.strictEqual(JSON.stringify(f.dm),before);
   const mutate=[f=>f.t.scope="weekly-local",f=>f.t.mapKey="foreign",f=>f.dm.myProfile.mission_progress.push(obs.cell),f=>f.dm.battleSubType="foreign",f=>f.dm.itemsDB=clone(f.dm.itemsDB),f=>f.dm.player2PlayerID=999];
   for(const fn of mutate){const z=fixture(row,obs.cell,type);fn(z);const changed=JSON.stringify(z.dm);assert.throws(()=>bridge.inventory(row.candidate,row.itemsDB,row.mapCodes,row.expectedKey,{},z.dm,z.t,obs.cell,type));assert.strictEqual(JSON.stringify(z.dm),changed);}
   tested++;
  }
 }
 assert.strictEqual(tested,11);
 assert.deepStrictEqual(results.map(r=>r.expectedKey),["visual-v1:1900001021:c916f584","visual-v1:1900001031:f847709d"]);
 assert.strictEqual(results[0].review.filter(r=>r.observed_hud[3]===null).length,2);
 assert.strictEqual(results[1].review.filter(r=>r.observed_hud[3]===null).length,0);
 console.log("PASS 11 candidate scratch inventories through actual source-translated preview, 66 rejected mismatched inputs, detached 1.5 hypothesis only, no source/caller changes.");
} finally {fs.rmSync(tmp,{recursive:true,force:true});}
