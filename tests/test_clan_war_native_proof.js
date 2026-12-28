// Source translation of actual pure AS methods. No native engine/network.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.resolve(__dirname,'..');
function trans(file,names,env={}){
 let s=fs.readFileSync(file,'utf8') .replace(/package\s*\{\s*public\s+class\s+\w+\s*\{/,'').replace(/\}\s*\}\s*$/,'');
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,'const $1')
 .replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)')
 .replace(/for each\((\w+) in ([^)]+)\)/g,'for ($1 of $2)')
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object|String)=/g,',$1=')
 .replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+(?:\[\w+\])?) is String\b/g,'(typeof $1=="string")')
 .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/catch\((\w+):Error\)/g,'catch($1)').replace(/\bint\(/g,'Math.trunc(');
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
let b=native();eq(proof.ownerTeam(b.dm,cfg),teams);
b.dm.myProfile.level=49;bad(()=>proof.ownerTeam(b.dm,cfg));
b.dm.myProfile.level=50;b.dm.myPlayerData.isBlockedFromPlayingInCompetitveBattles=()=>"blocked";bad(()=>proof.ownerTeam(b.dm,cfg));
b=native();
const a=api.reserve(fresh(),clock(4),A,B,"native-player"),ownerToken={warRoute:true};ok(a);
let marker=proof.start(b.dm,b.screen,a.state,a.ticket,ownerToken);
eq(marker.own.order,[1,2,0]);eq(marker.enemy.order,[2,0,1]);
eq(marker.own.hp,[1000,1100,1200]);eq(marker.enemy.hp,[1000,1100,1200]);
eq(proof.terminal(b.dm,b.screen,a.state,a.ticket,marker,{}, "youWon"),null);
eq(proof.terminal(b.dm,{mechBattleDatas:b.screen.mechBattleDatas},a.state,a.ticket,marker,ownerToken,"youWon"),null);
eq(proof.terminal(b.dm,b.screen,a.state,{...a.ticket,scope:"arena"},marker,ownerToken,"youWon"),null);
// Real slot order independent of selected mech; enemy overkill clamps zero.
for(let i=1;i<=3;i++)b.screen.mechBattleDatas["2_"+i].HP=-5;
b.screen.mechBattleDatas["1_1"].HP=500;b.screen.mechBattleDatas["1_2"].HP=0;
const e=proof.terminal(b.dm,b.screen,a.state,a.ticket,marker,ownerToken,"youWon");
eq(e.ownEnd,[1000,500,0]);eq(e.enemyEnd,[0,0,0]);eq(e.nativeVerified,true);
const done=api.finish(a.state,a.ticket,e);ok(done);ok(done.result.score<1431);ok(done.result.score>0);
eq(proof.terminal(b.dm,b.screen,done.state,a.ticket,marker,ownerToken,"youWon"),null);
// Missing or replaced native reserve row must fail closed; no reconstruction.
b=native();marker=proof.start(b.dm,b.screen,a.state,a.ticket,ownerToken);
b.screen.mechBattleDatas["2_3"]=copy(b.screen.mechBattleDatas["2_3"]);
eq(proof.terminal(b.dm,b.screen,a.state,a.ticket,marker,ownerToken,"youWon"),null);
b=native();marker=proof.start(b.dm,b.screen,a.state,a.ticket,ownerToken);b.screen.mechBattleDatas["2_3"].HPMax++;
eq(proof.terminal(b.dm,b.screen,a.state,a.ticket,marker,ownerToken,"youLost"),null);
b=native();delete b.screen.mechBattleDatas["2_3"];bad(()=>proof.start(b.dm,b.screen,a.state,a.ticket,ownerToken));
b=native();b.dm.gameType=3;bad(()=>proof.start(b.dm,b.screen,a.state,a.ticket,ownerToken));
b=native();b.screen.mechBattleDatas["2_1"].mechStructure.torso=b.screen.mechBattleDatas["2_2"].mechStructure.torso;
bad(()=>proof.start(b.dm,b.screen,a.state,a.ticket,ownerToken)); // duplicate instance across side
b=native();const p=b.playerItems["2_"+b.screen.mechBattleDatas["2_1"].mechStructure.torso];p.colorID=22;
bad(()=>proof.start(b.dm,b.screen,a.state,a.ticket,ownerToken)); // unexpected paint (not native earned)
b=native();marker=proof.start(b.dm,b.screen,a.state,a.ticket,ownerToken);
const abandon=api.abandon(a.state,a.ticket);
eq(proof.terminal(b.dm,b.screen,abandon.state,a.ticket,marker,ownerToken,"playerQuit"),null);
console.log("PASS",n,"native proof assertions with actual public field names: 3×3 slot reorder, original IDs, native optional paint, full six HP rows, stale/different scope/owner/row, cold abandonment.");
