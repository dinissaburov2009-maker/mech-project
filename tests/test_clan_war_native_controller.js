// Source translation of actual pure AS methods. No native engine/network.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.resolve(__dirname,'..');
function trans(file,names,env={}){
 let s=fs.readFileSync(file,'utf8') .replace(/package\s*\{\s*public\s+class\s+\w+\s*\{/,'').replace(/\}\s*\}\s*$/,'');
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,'const $1').replace(/\b(?:public|private) static var (\w+):\w+/g,'let $1').replace(/\s+as Array/g,'')
 .replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)')
 .replace(/for each\((\w+) in ([^)]+)\)/g,'for ($1 of $2)')
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,\s*(\w+):(?:Number|int|uint|Boolean|Array|Object|String)=/g,',$1=')
 .replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+(?:\[\w+\])?) is String\b/g,'(typeof $1=="string")')
 .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/catch\((\w+):Error\)/g,'catch($1)').replace(/\bint\(/g,'Math.trunc(')
 .replace(/,([\w]+):(?:Number|int|uint|Boolean|Array|Object|String)(?=;|,)/g,',$1')
 .replace(/\buint\(/g,'Math.trunc(');
 if(file.endsWith('LocalClanWarNativeController.as')){
   assert.ok(s.includes('const ENABLED=false'));s=s.replace('const ENABLED=false','const ENABLED=true');
 }
 return vm.runInNewContext(s+'\n({'+names.join(',')+'})',env)
}
const api=trans(path.join(root,"scripts/LocalClanWarModel.as"),["SCOPE","POLICY","settings","validSettings","clockAt","team","validTeam","verifyRoster","estimate","fresh","valid","observe","reserve","finish","abandon","summary","prizePreview"]);
const raw=JSON.parse(fs.readFileSync(path.join(root,"original_server_data.json"),"utf8").replace(/^\uFEFF/,'')).generalSettings;
const cfg=api.settings(raw);
let n=0;function eq(a,b){n++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
const copy=x=>JSON.parse(JSON.stringify(x));
eq([cfg.minMembers,cfg.maxMembers,cfg.attacks,cfg.level,cfg.prOffset,cfg.multiplier,cfg.hpPart,cfg.coinRatio],[5,24,3,50,22,100,.25,.002]);
eq(cfg.phases,[0,0,0,1,1,2,2]);ok(api.validSettings(cfg));bad(()=>api.settings({...raw,mechBuildsMinXPLevel:1}));
// Synthetic ItemCache-shaped fixture, not actual original item IDs.
const items={
 100:{itemID:100,type:"torso",powerRating:70,weight:350},
 101:{itemID:101,type:"leg",powerRating:50,weight:150},
 102:{itemID:102,type:"sideWeapon",powerRating:40,weight:60},
 103:{itemID:103,type:"module",powerRating:10,weight:30},
 104:{itemID:104,type:"teleport",powerRating:5,weight:0}
};
const single=Array.from({length:22},()=>[0,0]);single[0]=[100,21];single[1]=[101,0];single[2]=[102,0];single[8]=[103,0];single[17]=[104,0];
const team=api.team([single,single,single],items,cfg);
eq(team.caps,[477,477,477]); // ceil((92*350+72*150+62*60+32*30)/100)=477
eq(team.weights,[590,590,590]);ok(api.validTeam(team));
let wrong=copy(single);wrong[1]=[102,0];bad(()=>api.team([wrong,single,single],items,cfg));
wrong=copy(single);wrong[0]=[0,0];bad(()=>api.team([wrong,single,single],items,cfg));
wrong=copy(single);wrong[20]=[0,6];bad(()=>api.team([wrong,single,single],items,cfg));
const proof=trans(path.join(root,"scripts/LocalClanWarNativeProof.as"),["teamFromParts","parts","ownerTeam","start","terminal"],{LocalClanWarModel:api});
const builds=Array.from({length:3},(_,i)=>[[100,"torso",0,0],[101,"leg",0,0],[102,"sideWeapon",i+1,0],[103,"module",i+1,0]]);
const teams=proof.teamFromParts(builds,items,cfg);
eq(proof.parts(teams),builds);
const duplicate=copy(builds);duplicate[0].push([102,"sideWeapon",1,0]);bad(()=>proof.teamFromParts(duplicate,items,cfg));
const altered=copy(builds);altered[0][1]=[100,"leg",0,0];bad(()=>proof.teamFromParts(altered,items,cfg));
const A="owner",B="enemy-1",D=86400000,anchor=1797928569000;
const clock=day=>api.clockAt(anchor+(day-1)*D,anchor);
const allies=[{id:A,kind:"local-owner",team:teams},...Array.from({length:4},(_,i)=>({id:"ally-"+(i+1),kind:"local-bot",team:teams}))];
const enemies=Array.from({length:5},(_,i)=>({id:"enemy-"+(i+1),kind:"local-bot",team:teams}));
const fresh=()=>api.fresh(cfg,clock(1),"local-clan-1",A,50,true,allies,enemies,"D");
const slots=["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","module1","module2","module3","module4","module5","module6","module7","module8","drone","teleport","charge","harpoon","shield","perk"];
// Mock the *actual* public native getters/shape (not an AVM2 claim).
function native(){
 const db=copy(items);for(const obj of Object.values(db))obj.canBeColored=true;
 const playerItems={},mechBattleDatas={},owned=[];
 const dm={LOCAL_PLAYER_ID:1,LOCAL_OPPONENT_ID:2,player1PlayerID:1,player2PlayerID:2,gameType:2,battleType:"regular",battleSubType:"mech",
 myProfile:{level:50},itemsDB:db,myPlayerData:{items:owned,isBlockedFromPlayingInCompetitveBattles:()=>null},
 areMechsReadyForBattle:n=>n===3,getPlayerItemData:(id,instance)=>playerItems[id+"_"+instance],getItemIDPowerColorID:()=>21};
 for(const id of [1,2]){
  let instance=0;const order=id===1?[1,2,0]:[2,0,1];
  for(let slot=1;slot<=3;slot++){
   const ix=order[slot-1],row=teams.lineup[ix],structure={itemType:"playerItemID",playerID:id};
   for(let j=0;j<slots.length;j++){
    const [item,color]=row[j];
    if(item===0){structure[slots[j]]=0;continue}
    const pi={playerItemID:++instance,itemID:item,colorID:id===2&&["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3"].includes(slots[j])?21:color};
    structure[slots[j]]=instance;playerItems[id+"_"+instance]=pi;
    if(id===1){const name=slots[j],equipmentType=name.replace(/[0-9]+$/,""),equipmentID=Number(name.match(/([0-9]+)$/)?.[1]||0);
      owned.push({...pi,equipped:ix+1,equipmentType,equipmentID});}
   }
   mechBattleDatas[id+"_"+slot]={playerID:id,mechID:slot,HP:1000+100*ix,HPMax:1000+100*ix,mechStructure:structure};
  }
 }
 return {dm,screen:{mechBattleDatas},playerItems};
}
const cycle=trans(path.join(root,"scripts/LocalClanWarCycle.as"),["KEY","fresh","valid","matchesBase","observe","register","reserve","finish","abandon"],{LocalClanWarModel:api});
const store=trans(path.join(root,"scripts/LocalClanWarDurableStore.as"),["current","initialize","commit"],{LocalClanWarCycle:cycle});
const roster=trans(path.join(root,"scripts/LocalClanWarLocalRoster.as"),["build"],{LocalClanWarModel:api,LocalClanWarNativeProof:proof});
const controller=trans(path.join(root,"scripts/LocalClanWarNativeController.as"),["active","reserve","nativeTeamCount","prepareOpponent","startProof","beforeNativeSave","ownsBattle","settle","cancelStarting","abandonPending","release"],{LocalClanWarModel:api,LocalClanWarNativeProof:proof,LocalClanWarCycle:cycle,LocalClanWarDurableStore:store});
let b=native();b.dm.myProfile.ladderProgress=100;
// Bounded deterministic NPC squads with distinct actual item IDs in mock
// catalog. Same item with another paint is not considered a distinct build.
for(let id=200;id<300;id++)b.dm.itemsDB[id]={itemID:id,type:"torso",powerRating:70,weight:350,canBeColored:true};
const choose=(dm,slot,seed,progress,level)=>[[200+(seed+slot)%100,"torso",0,0],[101,"leg",0,0],[102,"sideWeapon",slot,0]];
const r1=roster.build(b.dm,cfg,7,A,choose),r2=roster.build(b.dm,cfg,7,A,choose);
eq(r1,r2);eq(r1.allies.length,5);eq(r1.enemies.length,5);ok(r1.local);ok(r1.enemyCap>=r1.allyCap*.75);ok(r1.enemyCap<=r1.allyCap*1.35);
ok(r1.allies.slice(1).every(x=>x.kind==="local-bot"));ok(r1.enemies.every(x=>x.kind==="local-bot"));
eq(new Set(r1.allies.concat(r1.enemies).map(x=>JSON.stringify(x.team.lineup.map(m=>m.map(p=>p[0])).sort()))).size,10);
bad(()=>roster.build(b.dm,cfg,7,A,()=>builds[0])); // no diversity: fail closed
// Controller uses fresh native-shaped synthetic registered teams; includes
// actual per-slot inventory staging and real-model terminal, not AIR UI.
b=native();const dm=b.dm;
Object.assign(dm.myProfile,{missionID:0,mission_layout:"",gold:123,tokens:456,XP:789,arenaCoins:12,battleCredits:10,ladderProgress:100,clanCoins:20,
 updateWinsTotal:()=>{}});
dm.battleMechsPerPlayer=3;dm["player2playerItemIDCounter"]=77;
const baseRoot={profile:{missionID:0,mission_layout:"",gold:123,tokens:456,XP:789},mechLocalArena:{wins:3},mechLocalClan:{version:1},mechLocalRaidWeeklyV1:{pending:null}};
dm.guestSharedObject={data:copy(baseRoot),calls:0,flush(){this.calls++;return "flushed";}};
const initial=cycle.fresh(A,anchor,anchor,cfg);ok(store.initialize(dm.guestSharedObject,initial));
let s=store.current(dm.guestSharedObject);
ok(store.commit(dm.guestSharedObject,cycle.register(s,anchor,"clan-one",50,true,allies,enemies,"D")));
const now=anchor+3*D;let calls=dm.guestSharedObject.calls;
dm.addInventoryItem=(pid,inv,item,slot,type,equip,color,power)=>{
 const counter="player"+pid+"playerItemIDCounter";inv[dm[counter]++]={item,slot,type,equip,color,power};
};
bad(()=>controller.reserve(dm,"clan-one",B,now,false));eq(dm.guestSharedObject.calls,calls);
const t=controller.reserve(dm,"clan-one",B,now,true);ok(t);ok(controller.active());eq(dm.guestSharedObject.calls,calls+1);
eq(controller.nativeTeamCount(dm,"regular","mech"),3);eq(controller.nativeTeamCount(dm,"mission","mech"),0);
eq(controller.prepareOpponent({},2,1),false);
ok(controller.prepareOpponent(dm,2,1));const inv=dm.playerData2Inventory;
eq(Object.keys(inv).length,builds.flat().length);ok(controller.prepareOpponent(dm,2,2));eq(dm.playerData2Inventory,inv);
ok(controller.startProof(dm,b.screen));ok(controller.ownsBattle(dm,b.screen));
// Native report reinitialization after forced jump must not reset original HP proof.
b.screen.mechBattleDatas["1_1"].HP=500;ok(controller.startProof(dm,b.screen));
eq(controller.startProof(dm,{mechBattleDatas:b.screen.mechBattleDatas}),false);
dm.myProfile.gold+=100;dm.myProfile.XP+=5;ok(controller.beforeNativeSave(dm));eq(dm.myProfile.gold,123);eq(dm.myProfile.XP,789);
for(let i=1;i<=3;i++)b.screen.mechBattleDatas["2_"+i].HP=0;
calls=dm.guestSharedObject.calls;
const result=controller.settle(dm,b.screen,"youWon",now);ok(result.verified);ok(result.score>0);eq(result.gold,0);eq(result.tokens,0);eq(result.coins,0);eq(result.xp,0);
eq(dm.guestSharedObject.calls,calls+1);eq(controller.settle(dm,b.screen,"youWon",now),result);eq(dm.guestSharedObject.calls,calls+1);
ok(controller.release(dm));ok(!controller.active());eq(controller.beforeNativeSave(dm),false);
for(const k of Object.keys(baseRoot))eq(dm.guestSharedObject.data[k],baseRoot[k]);
bad(()=>controller.reserve(dm,"clan-one",B,now,true)); // already attacked
const t2=controller.reserve(dm,"clan-one","enemy-2",now,true);ok(t2);ok(controller.cancelStarting(dm,now));ok(!controller.active());
eq(store.current(dm.guestSharedObject).current.attacks[1].outcome,"abandon");
const s2=store.current(dm.guestSharedObject),pending=cycle.reserve(s2,now,"clan-one",A,"enemy-3","native-player");
ok(store.commit(dm.guestSharedObject,pending));eq(controller.abandonPending(dm,pending.result,now,false,true),false);
ok(controller.abandonPending(dm,pending.result,now,true,true));eq(store.current(dm.guestSharedObject).current.attacks[2].outcome,"abandon");
for(const k of Object.keys(baseRoot))eq(dm.guestSharedObject.data[k],baseRoot[k]);
console.log("PASS",n,"local roster/native controller assertions. Explicit test-only flag, scratch inventory, three slots, same durable War ticket, no ordinary native save/reward, cold abandon. Not Android runtime.");
