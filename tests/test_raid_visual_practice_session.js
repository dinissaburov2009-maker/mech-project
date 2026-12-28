// Staged production AS3 constructor logic tested with explicit native mocks.
// Real Flex isolated compile separately; no native mission activated here.
const fs=require("fs"),assert=require("assert"),vm=require("vm"),cp=require("child_process"),path=require("path");
const root=path.resolve(__dirname,"..");
const pathFor=file=>{
 const local=path.join(root,"scripts",file);if(fs.existsSync(local))return local;
 for(const p of ["../candidate-gate/scripts","../candidate-gate-review/scripts"]){let x=path.join(root,p,file);if(fs.existsSync(x))return x;}
 throw Error("Missing "+file);
};
const results=[...JSON.parse(fs.readFileSync(process.argv[2],"utf8")),...JSON.parse(fs.readFileSync(process.argv[3],"utf8"))];
const clone=x=>JSON.parse(JSON.stringify(x));
function fakeCapture(id,tier,team){
 const members=Array.from({length:team},()=>[{slot:"torso",item:40001,original:40001,color:0},{slot:"leg",item:40002,original:40002,color:0}]);
 return {raidID:id,raidDay:tier+1,currentLevel:tier,mechsPerPlayer:team,mapLayout:{themeID:1,layout:{rows:2,columns:3,startLocation:5,layout:"BS_2|XX_4_6"}},rosters:[{type:"BS",mapCount:1,members}]};
}
const c468=fakeCapture(468,0,1),c467=fakeCapture(467,3,2);
const nativeItems={40001:{type:"torso",weight:50},40002:{type:"leg",weight:50}};
function trans(file,cls){
 let s=fs.readFileSync(pathFor(file),"utf8");
 s=s.replace(new RegExp("package\\s*\\{\\s*public\\s+class\\s+"+cls+"\\s*\\{"),"").replace(/\}\s*\}\s*$/,"");
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
 s=s.replace(/(?:private|public) static var /g,"var ").replace(/,\s*(\w+):Object(?=[,;])/g,",$1");
 s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
 s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
 s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Object|Array|String|Number|int|uint)=/g,",$1=").replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")');
 return s.replace(/,(\w+):Number(?=;)/g,",$1").replace(/\buint\(/g,"toUint(").replace(/\b([\w.]+\[\w+\]) is Array\b/g,"Array.isArray($1)").replace(".sort(Array.NUMERIC)",".sort((a,b)=>a-b)").replace(/ as Array/g,"").replace(/\bint\(/g,"Math.trunc(").replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace("function(a:Array,b:Array):Number","function(a,b)").replace(/for each\((\w+) in ([^)]+)\)/g,"for ($1 of $2)").replace(/catch\((\w+):Error\)/g,"catch($1)").replace(/,(\w+):(?:Boolean|\*)=/g,",$1=");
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
const candidate=vm.runInNewContext(trans("LocalRaidVisualCandidateDraft.as","LocalRaidVisualCandidateDraft")+"\n({preview,keyFor})",{LocalRaidMapPlan:planApi,toUint:x=>x>>>0});
const registry=vm.runInNewContext(trans("OfflineRaidVisualCandidates.as","OfflineRaidVisualCandidates")+"\n({review,keys})",{LocalRaidVisualCandidateDraft:candidate});
function session(){return vm.runInNewContext(trans("LocalRaidMapSession.as","LocalRaidMapSession")+"\n({selectorIdle,pendingTier,begin,resume,incompatible,discardIncompatible,owns,beforeNativeSave,opponent,finish,team,battleResult,settle,release,releaseAfterNativeClear,isSettled,beginVisualPractice,resumeVisualPractice,pendingVisualKey,visualIncompatible,discardVisualIncompatible})",{OfflineRaidVisualCandidates:registry,LocalRaidMapPlan:planApi,LocalRaidNativeDraft:api,LocalRaidResumeDraft:resumeApi,LocalRaidBattleReportEvidence:reportApi,OfflineRaid468:{snapshot:()=>c468},OfflineRaid:{snapshot:()=>c467},trace:()=>{},uint:Math.trunc,toUint:Math.trunc});}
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
function visualFixture(row){
 const x=fixture();Object.assign(x.itemsDB,row.itemsDB);x.missionMapObjectDB=row.mapCodes;x.computerDifficultyMultiplier=17;return x;
}
let checks=0,encounters=0;
function eq(a,b){checks++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}
function bad(fn){checks++;assert.throws(fn)}
for(const row of results){
 const x=visualFixture(row),s=session(),key=row.expectedKey,before=raw(x);
 const plan=registry.review(x,key).plan;const t=s.beginVisualPractice(x,key,Stats,Mission);
 eq(t.scope,"public-visual-practice");eq(raw(x),before);eq(s.owns(x),true);eq(x.myProfile.mission_startingPosition,plan.start);
 const saved=clone(x.guestSharedObject.data[KEY]);
 // Returned ticket cannot mutate private active state.
 t.scope="bad";t.mapKey="bad";
 for(const cell of plan.required){
  const enc=plan.tiles[cell];Object.assign(x,{player2PlayerID:2,battleType:"mission",battleSubType:enc.type,battleMechsPerPlayer:plan.team,mission_battleRow:Math.ceil(cell/plan.columns),mission_battleColumn:(cell-1)%plan.columns+1});
  eq(s.opponent(x,2,1),true);eq(x.computerDifficultyMultiplier,row.candidate.multiplier);
  eq(Object.values(x.playerData2Inventory).map(p=>p.itemID),planApi.inventoryRows(enc).map(p=>p.item));eq(raw(x),before);encounters++;
 }
 const cell=plan.required[0];x.myProfile.mission_playerPosition=cell;x.myProfile.mission_progress.push(cell);x.myProfile.mission_mechStats[0].hp-=23;
 eq(s.beforeNativeSave(x,"missionBaseMap destroyMapObject"),true);
 const stable=clone(x.guestSharedObject.data[KEY]);eq(stable.pending.stats[0].hp,saved.pending.stats[0].hp-23);eq(stable.pending.progress,[cell]);
 const y=visualFixture(row),ss=session();y.guestSharedObject.data[KEY]=stable;const untouched=raw(y);
 eq(ss.pendingVisualKey(y,Stats,Mission),key);bad(()=>ss.pendingTier(y,Stats,Mission));bad(()=>ss.resume(y,c468,Stats,Mission));
 eq(ss.resumeVisualPractice(y,key,Stats,Mission),true);eq(y.myProfile.mission_mechStats[0].hp,stable.pending.stats[0].hp);eq(y.myProfile.mission_playerPosition,cell);eq(y.myProfile.mission_startingPosition,plan.start);
 Object.assign(y,{player2PlayerID:2,battleType:"mission",battleSubType:"mech",battleMechsPerPlayer:plan.team});
 eq(ss.battleResult(y,{finishBattleVSComputerSuccess(...args){eq(args.slice(0,5),[0,0,0,0,null])}},"youWon"),true);
 eq(ss.finish(y,"abort"),true);eq(raw(y),untouched);eq(y.computerDifficultyMultiplier,17);eq(y.guestSharedObject.data[KEY].pending,null);
 const z=visualFixture(row),zs=session();z.guestSharedObject.data[KEY]=clone(stable);z.myPlayerData.items[0].colorID=1;const proof=zs.visualIncompatible(z,key,Stats,Mission);
 assert(proof);bad(()=>zs.resumeVisualPractice(z,key,Stats,Mission));eq(zs.discardVisualIncompatible(z,key,proof+"stale",Stats,Mission),false);
 eq(zs.discardVisualIncompatible(z,key,proof,Stats,Mission),true);eq(z.guestSharedObject.data[KEY].pending,null);
 const q=visualFixture(row),qs=session();q.guestSharedObject.data[KEY]=clone(stable);
 q.guestSharedObject.data[KEY].pending.ticket.scope="weekly-local";bad(()=>qs.pendingVisualKey(q,Stats,Mission));bad(()=>qs.resumeVisualPractice(q,key,Stats,Mission));bad(()=>qs.resume(q,c467,Stats,Mission))
}
for(const cap of [c468,c467]){
 const x=fixture(),s=session();Object.assign(x.itemsDB,nativeItems);x.computerDifficultyMultiplier=19;
 const t=s.begin(x,cap,Stats,Mission);eq(t.scope,undefined);const pn=planApi.build(cap);
 Object.assign(x,{player2PlayerID:2,battleType:"mission",battleSubType:"boss",battleMechsPerPlayer:pn.team,mission_battleRow:1,mission_battleColumn:2});
 eq(s.opponent(x,2,1),true);eq(x.computerDifficultyMultiplier,1);
 const y=fixture(),ss=session();y.guestSharedObject.data[KEY]=clone(x.guestSharedObject.data[KEY]);
 eq(ss.pendingTier(y,Stats,Mission),pn.tier+1);bad(()=>ss.pendingVisualKey(y,Stats,Mission));
 eq(ss.resume(y,cap,Stats,Mission),true);eq(ss.finish(y,"abort"),true);
}
eq(encounters,19);console.log("PASS "+encounters+" candidate opponent inventories, "+checks+" source-only lifecycle checks, cold resume, no cross-scope takeover or wallet/arena mutation; synthetic exact-capture-shape fallback 1 unchanged. No native compile or Android.");
