// Actual ActionScript strategy helper mechanically translated for deterministic
// tests. Native binding/bytecode checked separately by test_arena_combat.py.
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync("scripts/LocalArenaTactics.as","utf8");
let code=raw.replace(/package\s*\{[\s\S]*?public class LocalArenaTactics\s*\{/,"")
 .replace(/\}\s*\}\s*$/,"")
 .replace(/private static var /g,"let ")
 .replace(/(?:private|public) static function /g,"function ")
 .replace(/:(?:\*|Number|Boolean|Object|String|Array|Error|void|int|uint)\b/g,"")
 .replace(/:\*(?=[,\)])/g,"")
 .replace(/\bint\(/g,"Math.trunc(").replace(/\buint\(/g,"toUint(");
const api=new Function("trace","toUint",code+"\nreturn {preferWeapon};")(()=>{},v=>v>>>0);
let checks=0;function eq(a,b){assert.strictEqual(a,b);checks++;}
function fixture(team=2,rank=1){
 const pid=7002,foe=7001,items={},rows={},snap={},queue=[],players={};
 const add=(id,slot,hp,energy,heat)=>{
  let key=id+"_"+slot,r={playerID:id,mechID:slot,HP:hp,HPMax:1000,energy,energyMax:200,heat,heatMax:200,
    bullets:10,rockets:10,mechStructure:{sideWeapon1:id*10+slot},usesMax:{sideWeapon1:0},uses:{sideWeapon1:0},
    currentStepCode:id===pid?3:6,currentStepVisual:id===pid?3:6,resist1:0,generalDamageRatio:1,shieldActive:false};
  rows[key]=r;snap[key]={HP:hp,energy,heat};
  items[id*10+slot]={rangeBase:1,rangeAddon:4,costEnergy:20,costHeat:20,bullets:0,rockets:0,damageBase:80,damageAddon:40,
    damageHeat:0,damageEnergy:0,HPAddon:0,damageType:1};
  return r;
 };
 for(let i=1;i<=team;i++)add(foe,i,1000,180,20);
 add(pid,1,220,70,20);add(pid,2,900,170,20);if(team===3)add(pid,3,750,170,20);
 players[pid]={AP:2,APMax:2,selectedMechID:1};players[foe]={selectedMechID:1};
 let bt={get_AP:()=>2,get_selectedMechID:i=>players[i===1?foe:pid].selectedMechID,
   get_HP:(i,s)=>snap[(i===1?foe:pid)+"_"+s].HP,
   get_energy:(i,s)=>snap[(i===1?foe:pid)+"_"+s].energy,
   get_heat:(i,s)=>snap[(i===1?foe:pid)+"_"+s].heat};
 let dm={LOCAL_PLAYER_ID:foe,LOCAL_OPPONENT_ID:pid,battleMechsPerPlayer:team,computerActions:null,getInterfacePlayerID:i=>i===pid?2:1,playersData:players,
  battleData:{map:{stepsTotal:10}},maxEquipment:{sideWeapon:6,topWeapon:2},getPlayerItemData:(id,ref)=>({itemID:ref}),itemsDB:items};
 let b={parent:{},currentPlayerID:pid,opponentPlayerID:foe,currentTurn:5,isFinishMoveActive:false,isWaitingForFinishMove:()=>false,
  mechBattleDatas:rows,getBattleTurnData:()=>bt,getMechSlot:(id,slot)=>id+"_"+slot,
  getWeaponsUnfired:(id,...flags)=>{eq(id,pid);eq(flags.every(x=>x===true),true);eq(flags.length,5);return b.candidates;},
  candidates:[],switchMechLocally:s=>queue.push(s)};
 function set(id,s,k,v){rows[id+"_"+s][k]=v;if(k in snap[id+"_"+s])snap[id+"_"+s][k]=v;}
 return {dm,b,bt,pid,foe,players,rows,items,queue,set,team,rank,call:(mid=1,caller="startNewActionSub")=>api.trySwitch(dm,b,pid,rank,mid,team,caller)};
}

function shotFixture(){
 let x=fixture(2,5),r=x.rows[x.pid+"_1"],item=x.items[x.pid*10+1];
 r.mechStructure.sideWeapon2=9001;r.usesMax.sideWeapon2=0;r.uses.sideWeapon2=0;
 x.items[9001]={...item};
 x.a=item;x.c=x.items[9001];
 x.list=[{type:"sideWeapon",equipmentID:1,damage:120},{type:"sideWeapon",equipmentID:2,damage:110}];
 x.resolver={
  getDamage:(type,v,pid)=>{eq(type,1);eq(pid,x.pid);return v},
  getHeatDamage:(v,pid)=>{eq(pid,x.pid);return v},
  getEnergyDamage:(v,pid)=>{eq(pid,x.pid);return v},
  getHPCost:(v,pid)=>{eq(pid,x.pid);return v}
 };
 x.pick=(seed=12,rank=5)=>api.preferWeapon(x.dm,x.b,x.pid,x.list,seed,rank,x.resolver);
 return x;
}
let x=shotFixture();eq(x.pick(),x.list[0]);
// A pure drain/heat candidate can carry a huge native scorer, but it does not
// become HP damage. Normalized direct base/range cue wins only vs unshielded.
x=shotFixture();x.a.damageBase=x.a.damageAddon=0;x.a.damageEnergy=500;x.a.damageHeat=500;x.list[0].damage=1200;
x.c.damageBase=130;x.set(x.foe,1,"HP",120);eq(x.pick(),x.list[1]);
x.rows[x.foe+"_1"].shieldActive=true;eq(x.pick(),x.list[0]);
x.rows[x.foe+"_1"].shieldActive=false;x.rows[x.pid+"_1"].generalDamageRatio=0.5;eq(x.pick(),x.list[0]);
x=shotFixture();x.a.damageBase=0;x.a.damageEnergy=500;x.list[0].damage=800;x.c.damageBase=80;
x.resolver.getDamage=(type,v,pid)=>v*2;x.set(x.foe,1,"HP",150);eq(x.pick(),x.list[1]);
x=shotFixture();x.a.damageBase=x.a.damageAddon=0;x.a.damageHeat=500;x.list[0].damage=800;
x.c.damageBase=80;x.set(x.foe,1,"HP",150);eq(x.pick(),x.list[0]); // no fake HP finisher
x=shotFixture();x.c.damageHeat=20;x.set(x.foe,1,"heat",195);eq(x.pick(),x.list[1]);
x.set(x.foe,1,"heat",10);eq(x.pick(),x.list[0]);
x=shotFixture();x.c.damageEnergy=30;x.set(x.foe,1,"energy",30);eq(x.pick(),x.list[1]);
x.set(x.foe,1,"energy",100);eq(x.pick(),x.list[0]);
x=shotFixture();x.c.damageHeat=10;x.set(x.foe,1,"heat",185);x.resolver.getHeatDamage=(v,pid)=>v*2;
eq(x.pick(),x.list[1]); // uses native normalized stat, not raw paint/tier
// Resource-aware near-equivalent choices, actual native scorer still favored
// when damage gain is significant.
x=shotFixture();x.a.costEnergy=60;x.set(x.pid,1,"energy",70);eq(x.pick(),x.list[1]);
x.list[0].damage=300;eq(x.pick(),x.list[0]);
x=shotFixture();x.a.costHeat=70;x.set(x.pid,1,"heat",125);eq(x.pick(),x.list[1]);
x=shotFixture();x.a.HPAddon=-40;eq(x.pick(),x.list[1]);x.resolver.getHPCost=(v,pid)=>-1;eq(x.pick(),x.list[0]);
x=shotFixture();x.list=[x.list[1]];eq(x.pick(),x.list[0]); // never add unseen weapon
x=shotFixture();x.list=[x.list[0],x.list[0],x.list[1]];eq(x.pick(),x.list[0]); // duplicate native tie
for(let mutate of [
 a=>a.list[1].damage=NaN,a=>a.list[1].equipmentID=0,a=>a.list[1].type="teleport",a=>a.c.damageHeat=NaN,
 a=>a.rows[a.pid+"_1"].generalDamageRatio=NaN,a=>a.bt.get_selectedMechID=()=>3,
 a=>a.b.currentPlayerID=a.foe,a=>a.dm.computerActions=[],a=>a.b.isFinishMoveActive=true,
 a=>a.set(a.pid,1,"heat",201),a=>a.rows[a.foe+"_1"].resist1=NaN,a=>a.resolver=null
]){let a=shotFixture();mutate(a);eq(a.pick(),null);}
x=shotFixture();eq(x.pick(1,11),null);
// Equivalent shots differ by stable deterministic near-tie preference across
// rivals and turns; non-equivalent high-value attacks remain stronger.
let hist=[0,0];for(let seed=1;seed<=1000;seed++){
 let a=shotFixture();a.list[0].damage=a.list[1].damage=100;
 let before=JSON.stringify([a.rows,a.items,a.list]),pick=a.pick(seed);
 eq(pick===a.list[0]||pick===a.list[1],true);hist[pick===a.list[0]?0:1]++;
 eq(a.pick(seed),pick);eq(JSON.stringify([a.rows,a.items,a.list]),before);
 a.list[0].damage=140;eq(a.pick(seed),a.list[0]);
}
assert.ok(hist[0]>100&&hist[1]>100);
let match=fs.readFileSync("scripts/LocalArenaMatch.as","utf8");
assert.ok(match.includes('battle.getBestWeaponsToFire(pid,dm.LOCAL_PLAYER_ID,true,true,true,true,true)'));
assert.ok(match.includes('skills.BMMechStatsResolver')&&match.includes('LocalArenaTactics.preferWeapon(dm,battle,pid,weapons,opponentSeed,rank,resolver)'));
console.log("PASS "+checks+" contextual legal-shot source assertions; tie preference "+hist.join("/")+" across 1000 seeds; native combat/runtime pending.");
