// Staged production AS3 constructor logic tested with explicit native mocks.
// Real Flex isolated compile separately; no native mission activated here.
const fs=require("fs"),assert=require("assert"),vm=require("vm"),cp=require("child_process"),path=require("path");
const root=path.resolve(__dirname,"..");
const c468=JSON.parse(cp.execFileSync("python",["scripts/raid468_reference.py"],{cwd:root,encoding:"utf8"}));
const c467=JSON.parse(cp.execFileSync("python",["-c","import sys,json;sys.path.insert(0,'scripts');import offline_raid;print(json.dumps(offline_raid.data()))"],{cwd:root,encoding:"utf8"}));
function trans(file,cls){
 let s=fs.readFileSync(path.join(root,"scripts",file),"utf8");
 s=s.replace(new RegExp("package\\s*\\{\\s*public\\s+class\\s+"+cls+"\\s*\\{"),"").replace(/\}\s*\}\s*$/,"");
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1");
 s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")");
 s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)");
 s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Object|Array|String|Number|int)=/g,",$1=").replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")');
 return s.replace(".sort(Array.NUMERIC)",".sort((a,b)=>a-b)").replace(/\bint\(/g,"Math.trunc(");
}
const planApi=vm.runInNewContext(trans("LocalRaidMapPlan.as","LocalRaidMapPlan")+"\n({build,encounter})");
const api=vm.runInNewContext(trans("LocalRaidNativeDraft.as","LocalRaidNativeDraft")+"\n({mission,opponentVector})",{LocalRaidMapPlan:planApi});
const p1=planApi.build(c468),p4=planApi.build(c467);
class Stats {constructor(){for(const k of ["hp","hpMax","energy","energyRegeneration","heat","heatCooling","bullets","rockets"])this[k]=0;}}
class Mission {}
class Mech {
 static ALL_ITEMS=["leg","torso","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","drone","shield","teleport","charge","harpoon","module1","module2","module3","module4","module5","module6","module7","module8","perk"];
 constructor(type){this.type=type;for(const k of ["leg","torso","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","drone"])this[k+"_colorID"]=0;}
}
function dm(){
 const obj={LOCAL_PLAYER_ID:1,LOCAL_OPPONENT_ID:2,player1PlayerID:1,gameType:2,myProfile:{missionID:0,mission_layout:"",gold:123,tokens:456,XP:789,currentStoryID:0}, guestSharedObject:{data:{profile:{missionID:0,mission_layout:""}}},weightMax:1000,weightOverload:10,itemsDB:{},myPlayerData:{items:[],isBlockedFromPlayingInCompetitveBattles:()=>null},areMechsReadyForBattle:()=>true,mechIsOverWeight:()=>0,doesMechHaveInvalidHPDueToOverload:()=>false,getOverloadHPPenaltyForWeight:w=>w>1000?(w-1000)*15:0};
 for(let i=1;i<=2;i++){
  for(const [id,type,w,hp,e,regen,h,c] of [[i*10+1,"torso",400,500*i,100,20,110,30],[i*10+2,"leg",300,200*i,20,10,20,10],[i*10+3,"module",100,100,10,5,10,5],[i*10+4,"sideWeapon",50,999,999,999,999,999]]){
   obj.itemsDB[id]={type,HPBase:hp,energyBase:e,energyAddon:regen,heatBase:h,heatAddon:c,bullets:0,rockets:0};
   obj.myPlayerData.items.push({itemID:id,equipped:i,equipmentType:type,equipmentID:type==="module"||type==="sideWeapon"?1:0,weight:w});
  }
 }
 for(const cap of [c467,c468])for(const g of cap.rosters)for(const m of g.members)for(const x of m)obj.itemsDB[x.item]??={type:"captured"};
 return obj;
}
let d=dm(),before=JSON.stringify(d),m=api.mission(d,p1,500001,0,Stats,Mission);
assert.strictEqual(JSON.stringify(d),before);
assert.strictEqual(m.mechsStats.length,1);assert.strictEqual(m.mechsStats[0].hp,800);
assert.strictEqual(m.mechsStats[0].energy,130);assert.strictEqual(m.mechsStats[0].energyRegeneration,35);
assert.strictEqual(m.gold,0);assert.strictEqual(m.xp,0);assert.strictEqual(m.startingPosition,23);assert.strictEqual(m.playerPosition,23);
m=api.mission(d,p4,500002,1,Stats,Mission);assert.strictEqual(m.mechsStats.length,2);assert.strictEqual(m.mechsStats[1].hp,1500);assert.strictEqual(m.mode,1);
for(const mutate of [x=>x.myProfile.missionID=5,x=>x.guestSharedObject.data.profile.mission_layout="stale",x=>x.player1PlayerID=3,x=>x.gameType=3,x=>x.areMechsReadyForBattle=()=>false,x=>x.mechIsOverWeight=()=>1,x=>x.doesMechHaveInvalidHPDueToOverload=()=>true]){
 d=dm();mutate(d);assert.throws(()=>api.mission(d,p1,500001,0,Stats,Mission));
}
d=dm();assert.throws(()=>api.mission(d,p4,500002,0,Stats,Mission));
let vec=[];const copy=JSON.stringify(d);
api.opponentVector(d,p1,1,"boss",Mech,vec);
assert.strictEqual(vec.length,1);assert.strictEqual(vec[0].perk,1159);assert.strictEqual(vec[0].playerID,2);
assert.strictEqual(vec[0].torso_colorID,21);assert.strictEqual(JSON.stringify(d),copy);
vec=[];api.opponentVector(d,p4,24,"tank",Mech,vec);assert.strictEqual(vec.length,2);
const no=[];assert.throws(()=>api.opponentVector(d,p4,24,"boss",Mech,no));assert.strictEqual(no.length,0);
d=dm();delete d.itemsDB[1159];assert.throws(()=>api.opponentVector(d,p1,1,"boss",Mech,no));assert.strictEqual(no.length,0);
console.log("PASS staged native typed map/stat/roster construction mocks for #468 and #467; no premium HP, currency, campaign, or network mutation.");
