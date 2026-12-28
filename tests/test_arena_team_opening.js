// Mechanically translated actual AS helper; model-only, not Android proof.
const fs=require("fs"),assert=require("assert");
const tactics=fs.readFileSync("scripts/LocalArenaTactics.as","utf8");
const opening=tactics.slice(tactics.indexOf("    // Team preview exposes"),tactics.indexOf("    // Pure decision. Health retreat"));
const whole=tactics.slice(tactics.indexOf("    private static function whole("),tactics.indexOf("    private static function row("));
let code=(whole+opening)
 .replace(/(?:private|public) static function /g,"function ")
 .replace(/:(?:\*|Number|Boolean|Object|String|Array|Error|void|int|uint)\b/g,"")
 .replace(/:\*(?=[,\)])/g,"")
 .replace(/\bint\(/g,"Math.trunc(")
 .replace(/\buint\(/g,"uint(")
 .replace(/for each\((.*?) in (.*?)\)/g,"for($1 of $2)");
const api=new Function("trace","function uint(v){return v>>>0;}\n"+code+"\nreturn {chooseOpening,pressure,matchup,ownPreview,visiblePreview,openingRoll};")(()=>{});
let checks=0;function eq(a,b){assert.deepStrictEqual(a,b);checks++}function ok(x){assert.ok(x);checks++}
function fixture(){
 const dm={LOCAL_PLAYER_ID:1,itemsDB:{},myPlayerData:{mechStructures:[]}};
 let n=1;
 function item(type,props){let id=n++;dm.itemsDB[id]=Object.assign({type,HPBase:0,energyBase:0,energyAddon:0,heatBase:0,heatAddon:0,resist1:0,resist2:0,resist3:0,damageType:1,damageBase:0,damageAddon:0,damageEnergy:0,damageHeat:0,costEnergy:0,costHeat:0,rangeAddon:5},props);return id;}
 const base=(props)=>item("torso",Object.assign({HPBase:1700,energyBase:500,energyAddon:220,heatBase:500,heatAddon:230},props));
 const leg=item("leg",{HPBase:500});
 const anti=base({energyBase:1000,energyAddon:800,resist3:170});
 const heat=base({heatBase:1000,heatAddon:800,resist2:170});
 const phys=base({resist1:170});
 const plain=base({});
 const energyWeapon=item("sideWeapon",{damageType:3,damageBase:280,damageEnergy:300,costEnergy:100});
 const heatWeapon=item("sideWeapon",{damageType:2,damageBase:280,damageHeat:300,costHeat:100});
 const physWeapon=item("sideWeapon",{damageType:1,damageBase:340,costEnergy:0,costHeat:0});
 const hidden=item("module",{energyBase:100000,energyAddon:100000,resist3:100000});
 const bolt=item("sideWeapon",{damageType:3,damageBase:600,damageEnergy:500,costEnergy:300});
 const chassis=(body,weapon)=>({torso:body,leg,sideWeapon1:weapon});
 const build=(body,weapon)=>[[body,"torso",0],[leg,"leg",0],[weapon,"sideWeapon",1]];
 dm.myPlayerData.mechStructures[1]=chassis(anti,energyWeapon);
 dm.myPlayerData.mechStructures[2]=chassis(anti,energyWeapon);
 dm.myPlayerData.mechStructures[3]=chassis(anti,energyWeapon);
 dm.getPlayerItemData=(pid,id)=>{eq(pid,1);if(id===hidden)throw Error("hidden module inspected");return {itemID:id};};
 // Trap private selections and modules; strategy must not read them.
 for(const m of dm.myPlayerData.mechStructures.filter(Boolean)){
   Object.defineProperty(m,"module1",{get(){throw Error("private module read")}});
   Object.defineProperty(m,"perk",{get(){throw Error("private perk read")}});
   Object.defineProperty(m,"drone",{get(){throw Error("nonvisible drone read")}});
 }
 Object.defineProperty(dm.myPlayerData,"selectedMechID",{get(){throw Error("hidden lead read")}});
 Object.defineProperty(dm,"battleData",{get(){throw Error("hidden order read")}});
 return {dm,build,anti,heat,phys,plain,energyWeapon,heatWeapon,physWeapon,bolt,leg};
}
let f=fixture();
const energyTeam=[f.build(f.plain,f.energyWeapon),f.build(f.anti,f.physWeapon),f.build(f.plain,f.heatWeapon)];
const human=[1,2,3],enemy=[1,2,3];
const match=(builds,team=2,rank=1,seed=17,mid=2)=>api.chooseOpening(f.dm,human,enemy,builds,team,rank,seed,mid);
const original=JSON.stringify(energyTeam);
let foe=api.visiblePreview(f.dm,1),score=energyTeam.map(b=>api.matchup(api.ownPreview(f.dm,b),foe));
ok(score[1]>score[0]);ok(score[1]>score[2]);
const outcomes={};
for(const team of [2,3])for(const rank of [1,5,10,15,20,25]){
 const counter={};for(let id=1;id<=500;id++){
  const order=match(energyTeam,team,rank,1234,id);
  eq(order.length,team);eq(new Set(order).size,team);
  ok(order.every(i=>enemy.includes(i)));eq(match(energyTeam,team,rank,1234,id),order);
  counter[order.join("")]=(counter[order.join("")]||0)+1;
 }
 console.log("distribution",team,rank,counter);ok(Object.keys(counter).length>=4);
 outcomes[team+"/"+rank]=counter;
 if(rank===1)ok(Object.entries(counter).filter(([k])=>k[0]==="2").reduce((v,[k,n])=>v+n,0)>=350);
}
eq(JSON.stringify(energyTeam),original);
// 2 available only: both mechs used, both lead orders across matches.
const set=new Set();for(let i=1;i<=200;i++){
 const a=api.chooseOpening(f.dm,[1,2],[1,2],energyTeam.slice(0,2),2,8,7,i);
 eq(a.length,2);ok(a.includes(1)&&a.includes(2));set.add(a.join(""));
}eq(set.size,2);
// Swap visible opposing attack type. Matching preference changes; not fixed slot.
for(const m of f.dm.myPlayerData.mechStructures.filter(Boolean)){
 m.torso=f.heat;m.sideWeapon1=f.heatWeapon;
}
const thermalTeam=[f.build(f.heat,f.physWeapon),f.build(f.plain,f.heatWeapon),f.build(f.plain,f.energyWeapon)];
foe=api.visiblePreview(f.dm,1);score=thermalTeam.map(b=>api.matchup(api.ownPreview(f.dm,b),foe));
ok(score[0]>score[1]);ok(score[0]>score[2]);
let preferred=0;for(let i=1;i<=500;i++)preferred+=match(thermalTeam,3,1,1234,i)[0]===1;
console.log("thermal",preferred,score);ok(preferred>=260);
// Strong physical armor reduces direct damage: use off-type counter.
for(const m of f.dm.myPlayerData.mechStructures.filter(Boolean)){
 m.torso=f.phys;m.sideWeapon1=f.physWeapon;
}
const resistanceTeam=[f.build(f.phys,f.physWeapon),f.build(f.plain,f.heatWeapon),f.build(f.phys,f.energyWeapon)];
foe=api.visiblePreview(f.dm,1);score=resistanceTeam.map(b=>api.matchup(api.ownPreview(f.dm,b),foe));ok(score[2]>score[0]);
// Fallback conservatively when data is missing, always legal.
eq(api.chooseOpening(null,human,enemy,energyTeam,2,1,10,1),[1,2]);
eq(api.chooseOpening(f.dm,[1,1,3],enemy,energyTeam,2,1,10,1),[1,2]);
eq(api.chooseOpening(f.dm,human,enemy,energyTeam.slice(0,1),2,1,10,1),[1,2]);
const integration=fs.readFileSync("scripts/LocalArenaMatch.as","utf8");
ok(integration.includes("LocalArenaTactics.chooseOpening(dm,ownPickSlots,enemyPickSlots,teamParts,"));
ok(integration.includes("dm.battleData.player2.chosenMechIDs=botSlots;"));
ok(integration.includes("mechStructures[botSlots[0]]);pickerPoint(\"confirmCloseDone\");"));
ok(!integration.includes("botSlots=[[1,2],[1,3],[2,3]][id%3]"));
console.log("PASS",checks,"source assertions across 6000 deterministic selections and counter cases",JSON.stringify(outcomes));
