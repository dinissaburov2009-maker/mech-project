// Production-source stable native map checkpoint (not activated, no save).
const fs=require("fs"),assert=require("assert"),vm=require("vm"),cp=require("child_process"),path=require("path");
const root=path.resolve(__dirname,"..");
const captures=JSON.parse(cp.execFileSync("python",["-c",
 "import sys,json;sys.path.insert(0,'scripts');import offline_raid,raid468_reference;print(json.dumps([raid468_reference.data(),offline_raid.data()]))"
],{cwd:root,encoding:"utf8"}));
function trans(file,cls){
 let s=fs.readFileSync(path.join(root,"scripts",file),"utf8");
 s=s.replace(new RegExp("package\\s*\\{\\s*public\\s+class\\s+"+cls+"\\s*\\{"),"").replace(/\}\s*\}\s*$/,"");
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
 s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
 s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
 s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Object|Array|String|Number|int)=/g,",$1=")
  .replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")')
  .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")');
 return s.replace(".sort(Array.NUMERIC)",".sort((a,b)=>a-b)").replace(/ as Array/g,"").replace(/\bint\(/g,"Math.trunc(")
  .replace("function(a:Array,b:Array):Number","function(a,b)");
}
const planApi=vm.runInNewContext(trans("LocalRaidMapPlan.as","LocalRaidMapPlan")+"\n({build})");
const api=vm.runInNewContext(trans("LocalRaidResumeDraft.as","LocalRaidResumeDraft")+"\n({equipment,snapshot,restore,incompatible})");
const stats=["hp","hpMax","energy","energyRegeneration","heat","heatCooling","bullets","rockets","energyOrigin","energyRegenerationOrigin","heatOrigin","heatCoolingOrigin","bulletsOrigin","rocketsOrigin"];
class Stats{constructor(){for(const k of stats)this[k]=0;this.missionOriginValuesCreated=false;}}
class Mission{}
const clone=x=>JSON.parse(JSON.stringify(x));
function fixture(plan){
 const t={id:1,week:20,day:1,tier:plan.tier,mapKey:plan.key,missionID:500001};
 const d={LOCAL_PLAYER_ID:1,player1PlayerID:1,gameType:2,myPlayerData:{items:[]},guestSharedObject:{data:{profile:{missionID:0,mission_layout:""}}},raidData:{isRaidInProgress:()=>true,currentLevel:plan.tier,mechsPerPlayer:plan.team,layout:plan.layout,themeID:plan.theme}};
 const rows=[];
 for(let i=1;i<=plan.team;i++){
  const r=new Stats();Object.assign(r,{hp:600*i,hpMax:900*i,energy:100,energyRegeneration:50,heat:150,heatCooling:60,missionOriginValuesCreated:true,energyOrigin:90,heatOrigin:145});rows.push(r);
  d.myPlayerData.items.push({playerItemID:i*100+1,itemID:13456,equipped:i,equipmentType:"torso",equipmentID:0,colorID:0,power:25,weight:300},
   {playerItemID:i*100+2,itemID:13457,equipped:i,equipmentType:"leg",equipmentID:0,colorID:2,power:125,weight:120});
 }
 const cleared=plan.required[1],damaged=plan.required[2],starts=[];
 starts[cleared]={player1Step:3,player2Step:6};
 starts[damaged]={player1Step:1,player2Step:8};
 d.myProfile={missionID:t.missionID,currentStoryID:2,mission_layout:plan.layout,mission_rows:plan.rows,
  mission_columns:plan.columns,mission_themeID:plan.theme,mission_startingPosition:plan.start,mission_playerPosition:cleared,
  mission_mechStats:rows,missionCurrentMechID:plan.team,mission_mode:Math.trunc(plan.tier/2),mission_difficulty:Math.trunc(plan.tier/2)+1,
  mission_colorID:301+Math.trunc(plan.tier/2),mission_flag:"",mission_gold:150,mission_xp:0,mission_upgrades:[],mission_loot:[],
  mission_progress:[cleared],mission_damagedEnemies:[damaged],mission_startPositions:starts};
 return [d,t];
}
for(const c of captures){
 const plan=planApi.build(c),[d,t]=fixture(plan),before=JSON.stringify(d),snap=api.snapshot(d,plan,t);
 assert.strictEqual(JSON.stringify(d),before);assert.strictEqual(snap.raidID,plan.raidID);
 const fresh={...d,myProfile:{missionID:0,mission_layout:""},myPlayerData:{items:[...d.myPlayerData.items].reverse().map((row,i)=>({...row,playerItemID:i+1}))}};
 const coldBefore=JSON.stringify(fresh),restored=api.restore(fresh,plan,t,clone(snap),Stats,Mission);
 assert.strictEqual(JSON.stringify(fresh),coldBefore);assert.strictEqual(restored.originalStart,plan.start);
 assert.strictEqual(restored.activeMech,plan.team);assert.strictEqual(restored.mission.playerPosition,d.myProfile.mission_playerPosition);
 assert.strictEqual(restored.mission.mechsStats.length,plan.team);assert(restored.mission.mechsStats[0] instanceof Stats);
 assert.strictEqual(JSON.stringify(restored.mission.mechsStats),JSON.stringify(d.myProfile.mission_mechStats));
 assert.strictEqual(restored.mission.colorID,301+Math.trunc(plan.tier/2));
 const legacy=clone(snap);legacy.color=1;assert(api.restore(fresh,plan,t,legacy,Stats,Mission));
 assert.strictEqual(JSON.stringify(restored.damaged),JSON.stringify(d.myProfile.mission_damagedEnemies));
 assert.strictEqual(JSON.stringify(restored.startPositions),JSON.stringify(d.myProfile.mission_startPositions));
 for(const mutate of [s=>s.ticket.id++,s=>s.ticket.scope="weekly-local",s=>s.ticket.rotationId="foreign",s=>s.raidID++,s=>s.position=0,s=>s.position=plan.start-1,s=>s.progress.push(s.progress[0]),s=>s.progress.push(plan.start),
  s=>s.damaged.push(plan.start),s=>s.stats[0].hp=s.stats[0].hpMax+1,s=>s.stats[plan.team-1].hp=0,
  s=>s.startPairs.push([...s.startPairs[0]]),s=>s.startPairs[0][1]=100,s=>s.difficulty=9,s=>s.color=309]){
   const bad=clone(snap);mutate(bad);assert.throws(()=>api.restore(fresh,plan,t,bad,Stats,Mission));
 }
 for(const mutate of [x=>x.myProfile.missionID=123,x=>x.guestSharedObject.data.profile.mission_layout="stale",
  x=>x.myPlayerData.items[0].playerItemID=x.myPlayerData.items[1].playerItemID,x=>x.myPlayerData.items[0].power++,x=>x.myPlayerData.items.pop(),x=>x.player1PlayerID=3]){
   const bad={...fresh,myProfile:clone(fresh.myProfile),myPlayerData:clone(fresh.myPlayerData),guestSharedObject:clone(fresh.guestSharedObject)};
   mutate(bad);assert.throws(()=>api.restore(bad,plan,t,snap,Stats,Mission));
 }
 for(const mutate of [x=>x.myProfile.mission_colorID=255,x=>x.myProfile.mission_upgrades=[3],x=>x.myProfile.mission_loot=[3],x=>x.myProfile.mission_progress.push(plan.start),
  x=>x.myProfile.mission_damagedEnemies=[plan.start],x=>x.myProfile.missionID++,x=>x.guestSharedObject.data.profile.missionID=123,x=>x.raidData.currentLevel++]){
   const [bad,tt]=fixture(plan);mutate(bad);assert.throws(()=>api.snapshot(bad,plan,tt));
 }
}
console.log("PASS exact independent Raid map checkpoint round-trip for two captured maps, native typed HP/stats/start steps, equipped identity, raw campaign and corrupt/foreign guards; no writes.");
