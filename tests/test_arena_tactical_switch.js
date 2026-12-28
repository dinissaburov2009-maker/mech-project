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
 .replace(/\bint\(/g,"Math.trunc(");
const api=new Function("trace",code+"\nreturn {choose,trySwitch,reset};")(()=>{});
let checks=0;function eq(a,b){assert.strictEqual(a,b);checks++;}
function fixture(team=2,rank=1){
 const pid=7002,foe=7001,items={},rows={},snap={},queue=[],players={};
 const add=(id,slot,hp,energy,heat)=>{
  let key=id+"_"+slot,r={playerID:id,mechID:slot,HP:hp,HPMax:1000,energy,energyMax:200,heat,heatMax:200,
    bullets:10,rockets:10,mechStructure:{sideWeapon1:id*10+slot},usesMax:{sideWeapon1:0},uses:{sideWeapon1:0},
    currentStepCode:id===pid?3:6,currentStepVisual:id===pid?3:6,resist1:0};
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
// Wounded switch uses best live reserve; only native queue changes, not HP,
// selected slot, AP, save, inventory or a direct action. Duplicate guarded.
for(let team of [2,3]){
 let x=fixture(team),before=JSON.stringify(x.rows);
 eq(x.call(),true);eq(x.queue.join(""),"2");eq(JSON.stringify(x.rows),before);eq(x.players[x.pid].selectedMechID,1);eq(x.players[x.pid].AP,2);
 eq(x.call(),true);eq(x.queue.length,1);
 x.players[x.pid].AP=1;x.players[x.pid].selectedMechID=2;eq(x.call(),false);eq(x.queue.length,1);
 x.players[x.pid].AP=2;x.b.currentTurn=7;x.set(x.pid,2,"HP",170);x.set(x.pid,1,"HP",750);if(team===3)x.set(x.pid,3,"HP",0);
 eq(x.call(),false);x.b.currentTurn=9;eq(x.call(),true);eq(x.queue.join(""),"21");
 x.players[x.pid].selectedMechID=1;x.b.currentTurn=13;x.set(x.pid,1,"HP",100);x.set(x.pid,2,"HP",900);eq(x.call(),false);eq(x.queue.join(""),"21");
}
let x=fixture(3);x.set(x.pid,3,"HP",990);eq(x.call(61),true);eq(x.queue.join(""),"3");
// Energy lock and heat pressure require a viable reserve weapon; never
// retreat merely because a single resource is low if current legal shot.
for(let pressure of ["energy","heat"]){
 let a=fixture(2);a.set(a.pid,1,"HP",900);a.set(a.pid,1,pressure,pressure==="energy"?10:195);
 eq(a.call(10),true);eq(a.queue.length,1);
 let b=fixture(2);b.set(b.pid,1,"HP",900);b.set(b.pid,1,pressure,pressure==="energy"?10:195);
 b.b.candidates=[{type:"sideWeapon",equipmentID:1}];eq(b.call(11),false);
 let c=fixture(2);c.set(c.pid,1,"HP",900);c.set(c.pid,1,pressure,pressure==="energy"?10:195);
 c.items[c.pid*10+2].rangeBase=5;eq(c.call(12),false);
 let d=fixture(2,15);d.set(d.pid,1,"HP",900);d.set(d.pid,1,pressure,pressure==="energy"?10:195);eq(d.call(13),false);
}
x=fixture();x.set(x.foe,1,"HP",70);x.b.candidates=[{type:"sideWeapon",equipmentID:1}];eq(x.call(14),false);eq(x.queue.length,0);
x=fixture();x.set(x.pid,2,"HP",0);eq(x.call(15),false);
x=fixture(3);x.set(x.pid,2,"HP",0);eq(x.call(16),true);eq(x.queue.join(""),"3");
x=fixture();x.items[x.pid*10+2].rangeBase=5;eq(x.call(17),false);x.set(x.pid,1,"HP",100);eq(x.call(17),true);
x=fixture(2,16);eq(x.call(18),false);
for(let mutate of [
 a=>a.dm.battleMechsPerPlayer=1,a=>a.b.parent=null,a=>a.b.currentPlayerID=a.foe,a=>a.b.opponentPlayerID=a.pid,
 a=>a.b.isFinishMoveActive=true,a=>a.b.isWaitingForFinishMove=()=>true,a=>a.dm.computerActions=[],
 a=>a.dm.getInterfacePlayerID=()=>0,a=>a.b.currentTurn=2,a=>a.players[a.pid].AP=1,a=>a.players[a.pid].APMax=3,
 a=>a.bt.get_AP=()=>1,a=>a.bt.get_selectedMechID=()=>2,a=>a.bt.get_energy=()=>0,
 a=>a.rows[a.pid+"_1"].currentStepVisual=8,a=>a.set(a.pid,1,"heat",205),a=>a.set(a.pid,2,"heat",205),a=>a.rows[a.pid+"_2"].playerID=a.foe,
 a=>a.rows[a.pid+"_2"].mechID=1,a=>a.rows[a.pid+"_2"].HP=NaN,
 a=>a.rows[a.pid+"_2"].energy=0,a=>a.dm.battleData.map.stepsTotal=3,
 a=>a.b.getWeaponsUnfired=()=>null,a=>a.players[a.foe]=null,
 a=>a.b.getWeaponsUnfired=()=>{throw Error("preflight");},a=>a.b.switchMechLocally=()=>{throw Error("queue");}
]){
 let bad=fixture();mutate(bad);eq(bad.call(19),false);eq(bad.queue.length,0);
}
x=fixture();eq(x.call(0),false);eq(x.call(20,"autopilot"),false);eq(x.queue.length,0);
eq(api.trySwitch(x.dm,x.b,x.foe,1,21,2,"startNewActionSub"),false);
eq(api.trySwitch(x.dm,x.b,x.pid,1,22,1,"startNewActionSub"),false);
// Deterministic stress of native rows, no overfit to one rank or setup.
let accepted=0;for(let i=0;i<2000;i++){
 let a=fixture(2+i%2,1+i%25);a.set(a.pid,1,"HP",20+i%980);
 if(i%7===0)a.set(a.pid,2,"HP",0);
 if(i%11===0&&a.team===3)a.set(a.pid,3,"HP",0);
 if(i%13===0)a.players[a.pid].AP=1;
 let before=JSON.stringify(a.rows),ok=a.call(100+i);eq(JSON.stringify(a.rows),before);
 eq(a.queue.length,ok?1:0);
 if(ok){accepted++;eq(a.dm.battleMechsPerPlayer>1,true);eq(a.rank<=15,true);eq(a.players[a.pid].AP,2);eq(a.rows[a.pid+"_"+a.queue[0]].HP>0,true);eq(a.queue[0]!==a.players[a.pid].selectedMechID,true);}
}
assert.ok(accepted>0&&accepted<2000);
let match=fs.readFileSync("scripts/LocalArenaMatch.as","utf8"),hook=fs.readFileSync("scripts/fix_admin_ui.py","utf8");
assert.ok(match.includes("rank:int=rankedRobotRank(dm,pid,b),match:uint=replayCaptureID()"));
assert.strictEqual((match.match(/LocalArenaTactics\.reset\(\)/g)||[]).length,2);
assert.ok(hook.includes("localArenaRankedSwitch")&&hook.includes("prefix+=dispatch_switch+game.jump(len(clear),0x12)+clear"));
console.log("PASS "+checks+" source assertions; "+accepted+" safe native switch requests across 2000 scenarios; actual AIR pending.");
