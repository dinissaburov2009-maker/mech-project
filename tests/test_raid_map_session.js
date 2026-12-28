// Staged production AS3 constructor logic tested with explicit native mocks.
// Real Flex isolated compile separately; no native mission activated here.
const fs=require("fs"),assert=require("assert"),vm=require("vm"),cp=require("child_process"),path=require("path");
const root=path.resolve(__dirname,"..");
const c468=JSON.parse(cp.execFileSync("python",["scripts/raid468_reference.py"],{cwd:root,encoding:"utf8"}));
const c467=JSON.parse(cp.execFileSync("python",["-c","import sys,json;sys.path.insert(0,'scripts');import offline_raid;print(json.dumps(offline_raid.data()))"],{cwd:root,encoding:"utf8"}));
// Native installed catalog (ordinary + boss/perk + vehicle-only records).
// Verify exact item kind and weight rather than inventing matching mock types.
const nativeItems=JSON.parse(cp.execFileSync("python",["-c",
 "import sys,json;sys.path.insert(0,'scripts');import offline_catalog,offline_bosses,offline_vehicles; rows=offline_catalog.catalog()[0]+offline_bosses.data()[1]+offline_vehicles.records()[0]; print(json.dumps({x['itemID']:{'type':x['type'],'weight':x['weight']} for x in rows}))"
],{cwd:root,encoding:"utf8",maxBuffer:10*1024*1024}));

function trans(file,cls){
 let s=fs.readFileSync(path.join(root,"scripts",file),"utf8");
 s=s.replace(new RegExp("package\\s*\\{\\s*public\\s+class\\s+"+cls+"\\s*\\{"),"").replace(/\}\s*\}\s*$/,"");
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
 s=s.replace(/(?:private|public) static var /g,"var ").replace(/,\s*(\w+):Object(?=[,;])/g,",$1");
 s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
 s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
 s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Object|Array|String|Number|int)=/g,",$1=").replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")');
 return s.replace(/\b([\w.]+\[\w+\]) is Array\b/g,"Array.isArray($1)").replace(".sort(Array.NUMERIC)",".sort((a,b)=>a-b)").replace(/ as Array/g,"").replace(/\bint\(/g,"Math.trunc(").replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace("function(a:Array,b:Array):Number","function(a,b)").replace(/for each\((\w+) in ([^)]+)\)/g,"for ($1 of $2)").replace(/catch\((\w+):Error\)/g,"catch($1)").replace(/,(\w+):(?:Boolean|\*)=/g,",$1=");
}
const planApi=vm.runInNewContext(trans("LocalRaidMapPlan.as","LocalRaidMapPlan")+"\n({build,encounter,inventoryRows,proof})");
const api=vm.runInNewContext(trans("LocalRaidNativeDraft.as","LocalRaidNativeDraft")+"\n({mission,opponentVector,inventoryForActiveEncounter})",{LocalRaidMapPlan:planApi});
const p1=planApi.build(c468),p4=planApi.build(c467);
class Stats {constructor(){for(const k of ["hp","hpMax","energy","energyRegeneration","heat","heatCooling","bullets","rockets","energyOrigin","energyRegenerationOrigin","heatOrigin","heatCoolingOrigin","bulletsOrigin","rocketsOrigin"])this[k]=0;this.missionOriginValuesCreated=false;}}
class Mission {constructor(){this.colorID=1;this.flag="";}}
class Mech {
 static ALL_ITEMS=["leg","torso","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","drone","shield","teleport","charge","harpoon","module1","module2","module3","module4","module5","module6","module7","module8","perk"];
 constructor(type){this.type=type;for(const k of ["leg","torso","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","drone"])this[k+"_colorID"]=0;}
}
function dm(){
 const obj={LOCAL_PLAYER_ID:1,LOCAL_OPPONENT_ID:2,player1PlayerID:1,gameType:2,myProfile:{missionID:0,mission_layout:"",gold:123,tokens:456,XP:789,currentStoryID:0}, guestSharedObject:{data:{profile:{missionID:0,mission_layout:""}}},weightMax:1000,weightOverload:10,itemsDB:{},myPlayerData:{items:[],isBlockedFromPlayingInCompetitveBattles:()=>null},areMechsReadyForBattle:()=>true,mechIsOverWeight:()=>0,doesMechHaveInvalidHPDueToOverload:()=>false,getOverloadHPPenaltyForWeight:w=>w>1000?(w-1000)*15:0};
 for(let i=1;i<=2;i++){
  for(const [id,type,w,hp,e,regen,h,c] of [[i*10+1,"torso",400,500*i,100,20,110,30],[i*10+2,"leg",300,200*i,20,10,20,10],[i*10+3,"module",100,100,10,5,10,5],[i*10+4,"sideWeapon",50,999,999,999,999,999]]){
   obj.itemsDB[id]={type,HPBase:hp,energyBase:e,energyAddon:regen,heatBase:h,heatAddon:c,bullets:0,rockets:0};
   obj.myPlayerData.items.push({playerItemID:id+100,colorID:0,power:25,itemID:id,equipped:i,equipmentType:type,equipmentID:type==="module"||type==="sideWeapon"?1:0,weight:w});
  }
 }
 for(const cap of [c467,c468])for(const g of cap.rosters)for(const m of g.members)for(const x of m)obj.itemsDB[x.item]??={type:"captured"};
 return obj;
}

const reportApi=vm.runInNewContext(trans("LocalRaidBattleReportEvidence.as","LocalRaidBattleReportEvidence")+"\n({summarize,validSummary})");
const resumeApi=vm.runInNewContext(trans("LocalRaidResumeDraft.as","LocalRaidResumeDraft")+"\n({equipment,snapshot,restore,incompatible})");
function session(){return vm.runInNewContext(trans("LocalRaidMapSession.as","LocalRaidMapSession")+"\n({selectorIdle,pendingTier,begin,resume,incompatible,discardIncompatible,owns,beforeNativeSave,opponent,finish,team,battleResult,settle,release,releaseAfterNativeClear,isSettled})",{LocalRaidMapPlan:planApi,LocalRaidNativeDraft:api,LocalRaidResumeDraft:resumeApi,LocalRaidBattleReportEvidence:reportApi,OfflineRaid468:{snapshot:()=>c468},OfflineRaid:{snapshot:()=>c467},trace:()=>{},uint:Math.trunc});}
const clone=x=>JSON.parse(JSON.stringify(x));
function fixture(){const x=dm(),p=x.myProfile,root=x.guestSharedObject.data;
 Object.assign(p,{currentMissionSlot:-1,currentMissionMode:0,missionCurrentMechID:1,mission_mechStats:[],mission_progress:[],mission_upgrades:[],mission_loot:[],battlesVSComputer:30,winsVSComputer:20,campaignWins:9,missionsCompleted:7,battleCredits:50,mission_gold:0,mission_xp:0});
 p.setCurrentMissionSlot=function(n){this.currentMissionSlot=n;};p.setCurrentMissionMode=function(n){this.currentMissionMode=n;};
 p.updateMissionData=function(m){Object.assign(this,{missionID:m.missionID,mission_layout:m.layout,mission_rows:m.rows,mission_columns:m.columns,mission_themeID:m.themeID,mission_startingPosition:m.playerPosition,mission_playerPosition:m.playerPosition,mission_mechStats:m.mechsStats,mission_progress:m.progress,mission_upgrades:m.upgrades,mission_loot:[],mission_flag:m.flag,mission_difficulty:m.difficulty,mission_mode:m.mode,mission_gold:m.gold,mission_xp:m.xp});};
 x.raidData={missionStatus:"x",day:1,currentLevel:0,isRaidInProgress(){return this.missionStatus==="c";}};
 root.profile=Object.assign(root.profile,{gold:p.gold,tokens:p.tokens,XP:p.XP,mapProgress:["v","x"]});root.items=[{itemID:1}];root.mechLocalArena={progress:9,pending:0};root.mechCampaignResume={version:1};
 x.guestSharedObject.flush=()=>"flushed";return x;
}
const KEY="mechLocalRaidMapPractice";
const raw=x=>{const r=clone(x.guestSharedObject.data);delete r[KEY];return JSON.stringify(r);};
for(const c of [c468,c467]){
 const pn=planApi.build(c),x=fixture(),s=session(),before=raw(x),initial=clone(x.myProfile);let saves=0;x.guestSharedObject.flush=()=>{saves++;return "flushed";};
 assert.strictEqual(s.beforeNativeSave(x,"ordinary"),false);const t=s.begin(x,c,Stats,Mission);assert(s.owns(x));assert.strictEqual(saves,1);assert.strictEqual(raw(x),before);
 const key=x.guestSharedObject.data[KEY],first=JSON.stringify(key);assert.strictEqual(key.pending.ticket.missionID,1000000001);assert.strictEqual(x.myProfile.currentStoryID,2);
 assert.throws(()=>s.begin(x,c,Stats,Mission));
 const cell=pn.required[1],enc=pn.tiles[cell];
 Object.assign(x,{player2PlayerID:2,battleType:"mission",battleSubType:enc.type,battleMechsPerPlayer:pn.team,mission_battleRow:Math.ceil(cell/pn.columns),mission_battleColumn:(cell-1)%pn.columns+1});
 for(const row of planApi.inventoryRows(enc)){x.itemsDB[row.item]=nativeItems[row.item];}
 assert.strictEqual(s.team(x),pn.team);let resultCalls=[];assert(s.battleResult(x,{finishBattleVSComputerSuccess(...args){resultCalls.push(args);}},"youWon"));assert.strictEqual(JSON.stringify(resultCalls[0].slice(0,5)),JSON.stringify([0,0,0,0,null]));
 assert(s.opponent(x,2,1));assert.strictEqual(Object.keys(x.playerData2Inventory).length,planApi.inventoryRows(enc).length);assert.strictEqual(x.computerDifficultyMultiplier,1);
 assert.throws(()=>s.opponent(x,1,1));
 x.myProfile.mission_playerPosition=cell;x.myProfile.mission_mechStats[0].hp-=50;
 x.mission_battleEnded_mechsStats=x.myProfile.mission_mechStats.map(r=>({...r}));assert(s.beforeNativeSave(x,"missionBaseMap battleEnded"));assert.strictEqual(saves,1);delete x.mission_battleEnded_mechsStats;
 x.myProfile.mission_progress.push(cell);
 assert(s.beforeNativeSave(x,"missionBaseMap addProgress"));assert.strictEqual(JSON.stringify(x.guestSharedObject.data[KEY]),first);assert.strictEqual(saves,1);
 x.mission_battleEnded_mechsStats=x.myProfile.mission_mechStats.map(r=>({...r,hp:r.hp-10}));assert(s.beforeNativeSave(x,"missionBaseMap destroyMapObject"));assert.strictEqual(saves,1);x.mission_battleEnded_mechsStats=x.myProfile.mission_mechStats.map(r=>({...r}));
 assert(s.beforeNativeSave(x,"missionBaseMap addProgress"));assert.strictEqual(saves,2);assert.strictEqual(raw(x),before);
 const stable=clone(x.guestSharedObject.data[KEY]);assert.strictEqual(stable.pending.position,cell);assert.strictEqual(stable.pending.stats[0].hp,x.myProfile.mission_mechStats[0].hp);
 x.myProfile.mission_mechStats[0].hp--;x.mission_battleEnded_mechsStats=x.myProfile.mission_mechStats.map(r=>({...r}));x.guestSharedObject.flush=()=>"pending";assert(s.beforeNativeSave(x,"missionBaseMap battleEnded"));assert.deepStrictEqual(clone(x.guestSharedObject.data[KEY]),stable);assert.strictEqual(raw(x),before);
 assert.strictEqual(s.finish(x,"win",pn.required.length,0),false);
 // New interpreter represents cold restart; instance IDs have been rebuilt.
 const cold=fixture(),ss=session();cold.guestSharedObject.data[KEY]=stable;cold.myPlayerData.items.reverse().forEach((a,i)=>a.playerItemID=i+1);
 assert(ss.resume(cold,c,Stats,Mission));assert(ss.owns(cold));assert.strictEqual(cold.myProfile.mission_startingPosition,pn.start);assert.strictEqual(cold.myProfile.mission_playerPosition,cell);
 cold.myProfile.mission_progress=Array.from(pn.required);cold.myProfile.winsVSComputer+=3;cold.myProfile.gold+=200;
 const beforeTerminal=raw(cold);cold.guestSharedObject.flush=()=>"pending";assert.throws(()=>ss.finish(cold,"win",pn.required.length,0));assert(ss.owns(cold));assert.deepStrictEqual(clone(cold.guestSharedObject.data[KEY]),stable);
 cold.guestSharedObject.flush=()=>"flushed";assert(ss.finish(cold,"win",pn.required.length,0));assert(!ss.owns(cold));assert(!ss.finish(cold,"win",pn.required.length,0));assert.strictEqual(cold.myProfile.missionID,0);assert.strictEqual(cold.myProfile.gold,initial.gold);assert.strictEqual(cold.myProfile.winsVSComputer,initial.winsVSComputer);assert.strictEqual(raw(cold),beforeTerminal);assert.strictEqual(cold.guestSharedObject.data[KEY].pending,null);
 assert.strictEqual(cold.guestSharedObject.data[KEY].last.outcome,"win");assert.strictEqual(ss.beforeNativeSave(cold,"ordinary"),false);
 ss.begin(cold,c,Stats,Mission);assert(ss.settle(cold,"abort"));assert(ss.isSettled(cold));assert(ss.owns(cold));assert(!ss.releaseAfterNativeClear(cold));assert(ss.beforeNativeSave(cold,"missionBaseMap battleEnded"));
 cold.myProfile.missionID=0;cold.myProfile.mission_layout="";assert(ss.releaseAfterNativeClear(cold));assert(!ss.owns(cold));assert.strictEqual(cold.guestSharedObject.data[KEY].sequence,2);
 ss.begin(cold,c,Stats,Mission);assert(ss.finish(cold,"loss"));assert.strictEqual(cold.guestSharedObject.data[KEY].last.outcome,"loss");
}
// Native returned nonwin: exact HP and ammunition, zeroed encounter tracking,
// no extra hostile progress, and a still-living team. Cold state cannot heal.
{
 const x=fixture(),s=session();const pn=planApi.build(c467),before=raw(x);
 s.begin(x,c467,Stats,Mission);
 const l=x.myProfile.mission_mechStats; x.myProfile.missionMechsAlive=()=>l.filter(r=>r.hp>0).length;
 x.myProfile.missionCurrentMechID=2;l[1].hp=0;l[0].hp-=15;
 const original=clone(x.guestSharedObject.data[KEY]);
 Object.assign(x,{mission_battleEnded:true,mission_battleEnded_playerWon:false,mission_battleRow:2,mission_battleColumn:3,mission_battleEnemyType:"tank",mission_battleEnded_mechsStats:l.map(r=>({...r}))});
 s.beforeNativeSave(x,"missionBaseMap battleEnded");assert.deepStrictEqual(clone(x.guestSharedObject.data[KEY]),original);
 Object.assign(x,{mission_battleRow:0,mission_battleColumn:0,mission_battleEnemyType:""});
 x.mission_battleEnded_mechsStats[0].hp--;s.beforeNativeSave(x,"missionBaseMap battleEnded");
 assert.deepStrictEqual(clone(x.guestSharedObject.data[KEY]),original);
 x.mission_battleEnded_mechsStats[0].hp=l[0].hp;
 // A stale or midfight call may not write.
 x.mission_battleEnded=false;s.beforeNativeSave(x,"missionBaseMap battleEnded");
 assert.deepStrictEqual(clone(x.guestSharedObject.data[KEY]),original);
 x.mission_battleEnded=true;s.beforeNativeSave(x,"missionBaseMap addProgress");
 assert.deepStrictEqual(clone(x.guestSharedObject.data[KEY]),original);
 s.beforeNativeSave(x,"missionBaseMap battleEnded");
 const saved=clone(x.guestSharedObject.data[KEY]);
 assert.strictEqual(saved.pending.activeMech,1);assert.strictEqual(saved.pending.stats[1].hp,0);
 assert.strictEqual(saved.pending.stats[0].hp,l[0].hp);assert.deepStrictEqual(saved.pending.progress,[]);
 assert.strictEqual(raw(x),before);
 x.mission_battleEnded_mechsStats[0].hp=l[0].hp=0;
 s.beforeNativeSave(x,"missionBaseMap battleEnded");
 assert.deepStrictEqual(clone(x.guestSharedObject.data[KEY]),saved);
 assert(s.finish(x,"loss"));assert.strictEqual(x.guestSharedObject.data[KEY].last.outcome,"loss");
 const cold=fixture(),ss=session();cold.guestSharedObject.data[KEY]=saved;assert(ss.resume(cold,c467,Stats,Mission));
 assert.strictEqual(cold.myProfile.missionCurrentMechID,1);assert.strictEqual(cold.myProfile.mission_mechStats[1].hp,0);
 assert.strictEqual(cold.myProfile.mission_mechStats[0].hp,saved.pending.stats[0].hp);
}
// Explicit cold equipment mismatch recovery. No writes on merely
// inspecting pending, no reset on cancellation, foreign/corrupt/active/stale
// snapshots rejected, failed flush rollback, sequence preserved.
{
 const old=fixture(),os=session();os.begin(old,c467,Stats,Mission);
 const saved=clone(old.guestSharedObject.data[KEY]);
 const x=fixture(),s=session();x.guestSharedObject.data[KEY]=clone(saved);
 const before=raw(x);
 assert.strictEqual(s.incompatible(x,c467,Stats,Mission),null);
 assert.strictEqual(s.incompatible(x,c468,Stats,Mission),null);
 assert.strictEqual(s.discardIncompatible(x,c467,"",Stats,Mission),false);
 x.myPlayerData.items[0].colorID=1;
 const proof=s.incompatible(x,c467,Stats,Mission);assert(proof);
 assert.strictEqual(raw(x),before);assert.deepStrictEqual(clone(x.guestSharedObject.data[KEY]),saved);
 assert.throws(()=>s.resume(x,c467,Stats,Mission));
 assert.strictEqual(s.discardIncompatible(x,c467,proof+"stale",Stats,Mission),false);
 let changed=clone(saved);changed.pending.position=999;x.guestSharedObject.data[KEY]=changed;
 assert.throws(()=>s.incompatible(x,c467,Stats,Mission));
 changed=clone(saved);changed.pending.equipment="not JSON";x.guestSharedObject.data[KEY]=changed;
 assert.throws(()=>s.incompatible(x,c467,Stats,Mission));
 x.guestSharedObject.data[KEY]=clone(saved);x.myProfile.missionID=123;
 assert.throws(()=>s.discardIncompatible(x,c467,proof,Stats,Mission));x.myProfile.missionID=0;
 x.guestSharedObject.flush=()=>"pending";assert.throws(()=>s.discardIncompatible(x,c467,proof,Stats,Mission));
 assert.deepStrictEqual(clone(x.guestSharedObject.data[KEY]),saved);assert.strictEqual(raw(x),before);
 x.guestSharedObject.flush=()=>"flushed";
 assert(s.discardIncompatible(x,c467,proof,Stats,Mission));
 assert.strictEqual(x.guestSharedObject.data[KEY].pending,null);
 assert.strictEqual(x.guestSharedObject.data[KEY].last.outcome,"abort");assert.strictEqual(raw(x),before);
 assert.strictEqual(s.discardIncompatible(x,c467,proof,Stats,Mission),false);
 let t=s.begin(x,c467,Stats,Mission);assert.strictEqual(t.id,2);assert.strictEqual(raw(x),before);
 assert.throws(()=>s.incompatible(x,c467,Stats,Mission));
}
for(const fail of [x=>x.guestSharedObject.flush=()=>"pending",x=>x.raidData.isRaidInProgress=()=>false,x=>x.guestSharedObject.data.profile.missionID=123,x=>x.myProfile.mission_layout="existing"]){
 const x=fixture(),s=session();fail(x);const before=raw(x);assert.throws(()=>s.begin(x,c468,Stats,Mission));assert(!s.owns(x));assert.strictEqual(raw(x),before);assert(!x.guestSharedObject.data[KEY]);
}
console.log("PASS native captured-map transaction with exact two capture plans, reserve/checkpoint/cold/reindex/zero-credit win/loss/abort and failed flush rollback; translated production source, not Android");

// Selector locks both capture identities and validates every pending field read-only.
for(const c of [c468,c467]){
 const tier=c.currentLevel+1,source=fixture(),ss=session();
 ss.begin(source,c,Stats,Mission);
 const saved=clone(source.guestSharedObject.data[KEY]);
 const x=fixture(),s=session();let writes=0;x.guestSharedObject.flush=()=>{writes++;return "flushed";};
 assert.strictEqual(s.pendingTier(x,Stats,Mission),0);
 x.guestSharedObject.data[KEY]=clone(saved);
 const rawBefore=JSON.stringify(x.guestSharedObject.data);
 assert.strictEqual(s.pendingTier(x,Stats,Mission),tier);
 x.myPlayerData.items[0].colorID=1;
 assert.strictEqual(s.pendingTier(x,Stats,Mission),tier);
 assert.strictEqual(JSON.stringify(x.guestSharedObject.data),rawBefore);
 for(const mutate of [s=>s.pending.ticket.tier=1,s=>s.pending.ticket.day=(s.pending.ticket.day+1)%6,s=>s.pending.ticket.mapKey+='bad',s=>s.pending.team=3,s=>s.pending.raidID=999,s=>s.pending.position=999,s=>s.pending.equipment='not JSON',s=>s.version=2]){
   const bad=clone(saved);mutate(bad);x.guestSharedObject.data[KEY]=bad;const unchanged=JSON.stringify(x.guestSharedObject.data);
   assert.throws(()=>s.pendingTier(x,Stats,Mission));assert.strictEqual(JSON.stringify(x.guestSharedObject.data),unchanged);
 }
 x.guestSharedObject.data[KEY]=clone(saved);x.myProfile.missionID=123;
 assert.throws(()=>s.pendingTier(x,Stats,Mission));assert.strictEqual(writes,0);
}
console.log("PASS both exact selector captures, matched/mismatched equipment, corrupt identity/geometry/version fail closed, zero writes");

// Observed native checkpoint evidence: no invented score/hit source, same
// transaction and rollback as existing practice. Both exact captured layouts.
for(const c of [c468,c467]){
 const pn=planApi.build(c),x=fixture(),s=session(),before=raw(x);
 const t=s.begin(x,c,Stats,Mission),l=x.myProfile.mission_mechStats;
 const get=()=>clone(x.guestSharedObject.data[KEY]);
 const start=get();assert(!start.pending.evidence.partial);
 assert.deepStrictEqual(start.pending.evidence.current,clone(l.map(r=>[r.hp,r.hpMax])));
 assert.deepStrictEqual(start.pending.evidence.events,[]);
 const cell=pn.required[0];Object.assign(x,{mission_battleEnded:true,mission_battleEnded_playerWon:true,
   mission_battleRow:Math.ceil(cell/pn.columns),mission_battleColumn:(cell-1)%pn.columns+1,mission_battleEnemyType:pn.tiles[cell].type});
 l[0].hp-=47;x.myProfile.mission_playerPosition=cell;x.mission_battleEnded_mechsStats=l.map(r=>({...r}));
 assert(s.beforeNativeSave(x,"missionBaseMap battleEnded"));assert.deepStrictEqual(get(),start);
 x.myProfile.mission_progress.push(cell);
 assert(s.beforeNativeSave(x,"missionBaseMap addProgress"));let stable=get();
 assert.strictEqual(stable.pending.evidence.events.length,1);
 assert.deepStrictEqual(stable.pending.evidence.events[0],{kind:"stable",before:start.pending.evidence.current,
   after:clone(l.map(r=>[r.hp,r.hpMax])),added:[cell]});
 assert(s.beforeNativeSave(x,"missionBaseMap battleEnded"));assert.deepStrictEqual(get(),stable);
 assert(s.beforeNativeSave(x,"missionBaseMap destroyMapObject"));assert.deepStrictEqual(get(),stable);
 // Flush failure must not persist the next observation or damage.
 const cell2=pn.required[1];x.myProfile.mission_playerPosition=cell2;x.myProfile.mission_progress.push(cell2);
 l[0].hp-=19;Object.assign(x,{mission_battleRow:Math.ceil(cell2/pn.columns),mission_battleColumn:(cell2-1)%pn.columns+1,mission_battleEnded_mechsStats:l.map(r=>({...r}))});
 x.guestSharedObject.flush=()=> "pending";s.beforeNativeSave(x,"missionBaseMap addProgress");assert.deepStrictEqual(get(),stable);
 x.guestSharedObject.flush=()=> "flushed";s.beforeNativeSave(x,"missionBaseMap addProgress");
 stable=get();assert.strictEqual(stable.pending.evidence.events.length,2);
 assert.strictEqual(stable.pending.evidence.events[1].before[0][0]-stable.pending.evidence.events[1].after[0][0],19);
 assert.deepStrictEqual(stable.pending.evidence.events[1].added,[cell2]);
 // Cold continuation keeps the exact prior sample chain; no reset or double.
 const cold=fixture(),ss=session();cold.guestSharedObject.data[KEY]=clone(stable);assert(ss.resume(cold,c,Stats,Mission));
 assert.deepStrictEqual(clone(cold.guestSharedObject.data[KEY]),stable);assert.strictEqual(raw(cold),before);
 // Native full terminal proof, only actual final remaining HP (clamped).
 cold.myProfile.mission_mechStats[0].hp=-13;
 cold.myProfile.mission_progress=Array.from(pn.required);
 cold.guestSharedObject.flush=()=> "pending";assert.throws(()=>ss.settle(cold,"win",pn.required.length,0));
 assert.deepStrictEqual(clone(cold.guestSharedObject.data[KEY]),stable);
 cold.guestSharedObject.flush=()=> "flushed";assert(ss.settle(cold,"win",pn.required.length,0));
 const last=clone(cold.guestSharedObject.data[KEY].last);assert.strictEqual(last.id,t.id);
 assert.strictEqual(last.evidence.events.length,3);assert.strictEqual(last.evidence.events[2].kind,"terminal");
 assert.strictEqual(last.evidence.current[0][0],0);
 assert.deepStrictEqual(last.evidence.events[2].added,Array.from(pn.required).filter(a=>a!==cell&&a!==cell2));
 assert.strictEqual(last.evidence.partial,pn.required.length>3);
 assert(!ss.settle(cold,"win",pn.required.length,0));assert.deepStrictEqual(clone(cold.guestSharedObject.data[KEY].last),last);
 assert.strictEqual(raw(cold),before);
}
// Old v111 saved attempts have no evidence: resume unchanged, start partial
// at the last known saved HP, even if a malformed optional journal exists.
for(const corrupt of [false,true]){
 const source=fixture(),ss=session();ss.begin(source,c467,Stats,Mission);
 const old=clone(source.guestSharedObject.data[KEY]);
 if(corrupt)old.pending.evidence.current[0][0]=42;else delete old.pending.evidence;
 const x=fixture(),s=session();x.guestSharedObject.data[KEY]=clone(old);const before=raw(x);
 assert(s.resume(x,c467,Stats,Mission));assert.deepStrictEqual(clone(x.guestSharedObject.data[KEY]),old);
 const l=x.myProfile.mission_mechStats;l[1].hp=-9;l[0].hp-=21;x.myProfile.missionMechsAlive=()=>1;
 Object.assign(x,{mission_battleEnded:true,mission_battleEnded_playerWon:false,mission_battleRow:0,
  mission_battleColumn:0,mission_battleEnemyType:"",mission_battleEnded_mechsStats:l.map(r=>({...r}))});
 s.beforeNativeSave(x,"missionBaseMap battleEnded");
 const e=clone(x.guestSharedObject.data[KEY].pending.evidence);assert(e.partial);assert.strictEqual(e.events.length,1);
 assert.deepStrictEqual(e.events[0].added,[]);assert.strictEqual(e.current[1][0],0);
 assert.strictEqual(e.origin[0][0]-e.current[0][0],21);assert.strictEqual(raw(x),before);
 assert(s.settle(x,"abort"));const f=clone(x.guestSharedObject.data[KEY].last);
 assert.deepStrictEqual(f.evidence,e);assert.strictEqual(f.outcome,"abort");assert.strictEqual(raw(x),before);
}
console.log("PASS captured Raid HP checkpoint evidence, two exact layouts, stable/cold/legacy/corrupt/failed flush/terminal/dedup; no score or rewards.");

// Native report is staged at actual result (not during animation), committed
// with exact stable cell/HP save; raw private report itself is not persisted.
function nativeReport(beforeHP,afterHP){
 const status=hp=>[2,hp,100,0,0,0,4,0,0,0,0,0,"X"].join("_");
 return {replay:"2-FW-S1",status1:status(beforeHP)+status(afterHP),status2:status(500)+status(500),
 playerDamage:[],opponentDamage:[{itemID:20,damage:beforeHP-afterHP}]};
}
for(const c of [c468,c467]){
 const pn=planApi.build(c),x=fixture(),s=session(),before=raw(x);
 s.begin(x,c,Stats,Mission);const l=x.myProfile.mission_mechStats,cell=pn.required[0],pre=l[0].hp;
 const get=()=>clone(x.guestSharedObject.data[KEY]);
 const initial=get();
 Object.assign(x,{player2PlayerID:2,battleType:"mission",mission_battleEnded:true,mission_battleEnded_playerWon:true,
  mission_battleRow:Math.ceil(cell/pn.columns),mission_battleColumn:(cell-1)%pn.columns+1,mission_battleEnemyType:pn.tiles[cell].type});
 let calls=0;const screen={finishBattleVSComputerSuccess(){calls++}};
 assert(s.battleResult(x,screen,"youWon",nativeReport(pre,pre-17)));assert.strictEqual(calls,1);
 assert.deepStrictEqual(get(),initial);
 x.myProfile.mission_playerPosition=cell;x.myProfile.mission_progress.push(cell);l[0].hp-=17;
 x.mission_battleEnded_mechsStats=l.map(r=>({...r}));
 x.guestSharedObject.flush=()=> "pending";s.beforeNativeSave(x,"missionBaseMap addProgress");assert.deepStrictEqual(get(),initial);
 x.guestSharedObject.flush=()=> "flushed";s.beforeNativeSave(x,"missionBaseMap addProgress");const snap=get();
 const event=snap.pending.evidence.events[0];assert.strictEqual(event.report.cell,cell);assert.strictEqual(event.report.result,"youWon");
 assert.strictEqual(event.report.summary.opponent.positiveEntries,1);assert.strictEqual(event.report.summary.opponent.rawPositiveDamage,17);
 assert.strictEqual(event.report.summary.completeActionStream,true);
 if(pn.team===1)assert.strictEqual(event.report.summary.hpAttribution.opponentActionLoss,17);
 else assert.strictEqual(event.report.summary.hpAttribution,null);
 assert(!event.report.summary.replay&&!event.report.summary.status1);
 s.beforeNativeSave(x,"missionBaseMap battleEnded");assert.deepStrictEqual(get(),snap);
 const cold=fixture(),ss=session();cold.guestSharedObject.data[KEY]=clone(snap);assert(ss.resume(cold,c,Stats,Mission));
 const l2=cold.myProfile.mission_mechStats,cell2=pn.required[1];
 Object.assign(cold,{player2PlayerID:2,battleType:"mission",mission_battleEnded:true,mission_battleEnded_playerWon:true,
  mission_battleRow:Math.ceil(cell2/pn.columns),mission_battleColumn:(cell2-1)%pn.columns+1,mission_battleEnemyType:pn.tiles[cell2].type});
 assert(ss.battleResult(cold,screen,"youWon",{opponentDamage:[]})); // absent/invalid report does not break play
 l2[0].hp-=5;cold.myProfile.mission_playerPosition=cell2;cold.myProfile.mission_progress.push(cell2);
 cold.mission_battleEnded_mechsStats=l2.map(r=>({...r}));
 ss.beforeNativeSave(cold,"missionBaseMap addProgress");
 const resumed=clone(cold.guestSharedObject.data[KEY]).pending.evidence;
 assert.strictEqual(resumed.events.length,2);assert.deepStrictEqual(resumed.events[0],event);assert(!resumed.events[1].report);
 assert.strictEqual(raw(cold),before);
}
// Returned nonwin report is scoped to cell but never marks it cleared.
{
 const c=c468,pn=planApi.build(c),x=fixture(),s=session(),before=raw(x);s.begin(x,c,Stats,Mission);
 const l=x.myProfile.mission_mechStats,cell=pn.required[0],pre=l[0].hp;
 Object.assign(x,{player2PlayerID:2,battleType:"mission",mission_battleRow:Math.ceil(cell/pn.columns),
 mission_battleColumn:(cell-1)%pn.columns+1,mission_battleEnemyType:pn.tiles[cell].type});
 assert(s.battleResult(x,{finishBattleVSComputerSuccess(){}},"playerQuit",nativeReport(pre,pre-19)));
 l[0].hp-=19;x.myProfile.missionMechsAlive=()=>1;
 Object.assign(x,{mission_battleEnded:true,mission_battleEnded_playerWon:false,mission_battleRow:0,
 mission_battleColumn:0,mission_battleEnemyType:"",mission_battleEnded_mechsStats:l.map(r=>({...r}))});
 s.beforeNativeSave(x,"missionBaseMap battleEnded");
 const e=clone(x.guestSharedObject.data[KEY]).pending.evidence;
 assert.deepStrictEqual(e.events[0].added,[]);assert.strictEqual(e.events[0].report.result,"playerQuit");
 assert.strictEqual(e.events[0].report.cell,cell);assert.strictEqual(e.events[0].report.summary.opponent.rawPositiveDamage,19);
 assert.strictEqual(raw(x),before);
}
console.log("PASS native report staging + exact atomic checkpoint, zero raw report / score / payout, both team sizes, failed commit, cold, invalid, quit.");
