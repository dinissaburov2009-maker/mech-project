// Actual source-translated ranked reaction boundary; no Android runtime.
const assert=require("node:assert/strict"),fs=require("node:fs");
const code=fs.readFileSync("scripts/LocalArenaTurnClock.as","utf8");
const nativePatch=fs.readFileSync("scripts/fix_admin_ui.py","utf8");
function extract(name){
    const re=new RegExp("(?:private|public) static function "+name+"\\("),a=code.search(re);assert.ok(a>=0,name);
    const b=code.indexOf("{",a);let depth=1,i=b+1;
    while(depth){assert.ok(i<code.length);if(code[i]==="{")depth++;if(code[i]==="}")depth--;i++;}
    return code.slice(a,i).replace(/(?:private|public) static function/g,"function")
        .replace(/:\s*(?:Object|String|Number|int|uint|Boolean|Function|Array|void|Error)(?=[\s,)=;{])/g,"");
}
let nextTimer=0,timers=new Map(),callbacks=new Map(),messages=[],activeID=1,running=true,competitive=true,black=false,modal=false,languageMissing=false,bubble=false;
const dm={LOCAL_PLAYER_ID:1,LOCAL_OPPONENT_ID:2,myProfile:{allowBattleChatMessages:true},playersData:{1:{battlePlayerID:1,HP:1000,selectedMechID:1},2:{battlePlayerID:2,HP:1000,selectedMechID:1}}};
const battle={currentTurn:1,currentPlayerID:2,parent:{},isFinishMoveActive:false};
const top={parent:{},mcPlayer2ChatBubble:{messageActive:()=>bubble},sendMessageSuccess:(text,id)=>messages.push([text,id])};
const sm={screenBattle:battle,screenBattleInterfaceTop:top,screenBlack:{isActive:()=>black},isScreenOpened:()=>modal};
const local={get battleRunning(){return running},competitiveHud:()=>competitive,replayCaptureID:()=>activeID};
const setTimer=(f,ms)=>{assert.ok(ms>=350&&ms<1000);let id=++nextTimer;timers.set(id,f);callbacks.set(id,f);return id};
const clearTimer=id=>timers.delete(id);
const getDef=name=>name.endsWith("BMLanguageManager")?{getInstance:()=>({getText:key=>languageMissing?key:"native:"+key})}:{SCR_CONFIRMATION:"c",SCR_BATTLE_RESULT:"r"};
const methods=["scoped","cancelReaction","resetReaction","reactionRoll","reactionKey","reactionScope","observeReaction"];
const h=new Function("dm","sm","LocalArenaMatch","setTimeout","clearTimeout","getDefinitionByName","trace",
"var int=Math.trunc,uint=x=>Math.trunc(x)>>>0,PKG='net.battleMechsMulti.managers.';"+
"var owner,top,turn,playerID,reactionTimer=0,reactionMatch=0,reactionObserved=0,reactionCount=0,reactionLast=-100,previousEnemyHP=NaN,previousEnemySlot=0;"+
"function data(){return dm}function screens(){return sm}"+
methods.map(extract).join("\n")+
"return {reactionKey,resetReaction,observeReaction,prepare:function(b){owner=b;top=sm.screenBattleInterfaceTop;turn=b.currentTurn;playerID=b.currentPlayerID},counts:function(){return [reactionCount,reactionLast,reactionTimer]}}")
(dm,sm,local,setTimer,clearTimer,getDef,()=>{});
function reset(id){
    h.resetReaction();activeID=id;running=competitive=true;black=modal=bubble=languageMissing=false;
    dm.myProfile.allowBattleChatMessages=true;dm.playersData[2]={battlePlayerID:2,HP:1000,selectedMechID:1};
    battle.parent={};battle.isFinishMoveActive=false;sm.screenBattle=battle;sm.screenBattleInterfaceTop=top;top.parent={};messages=[];
}
function step(turn,actor,hp=1000,slot=1){
    battle.currentTurn=turn;battle.currentPlayerID=actor;dm.playersData[2].HP=hp;dm.playersData[2].selectedMechID=slot;
    h.prepare(battle);h.observeReaction(battle,dm,sm);
}
function fire(){for(const [id,f] of [...timers]){timers.delete(id);f()}}
let welcome=0,damage=0,idle=0;
for(let id=1;id<=5000;id++){
    if(h.reactionKey(id,1,NaN,1000,false))welcome++;
    const k=h.reactionKey(id,3,1000,750,true);if(k){assert.match(k,/^taunt_gg[12]$/);damage++}
    const q=h.reactionKey(id,3,1000,1000,true);if(q){assert.match(q,/^taunt_comeOn[123]$/);idle++}
    assert.equal(h.reactionKey(id,3,1000,750,false),null);
    assert.equal(h.reactionKey(id,3,1000,0,true),null);
}
assert.ok(welcome>1000&&welcome<1500&&damage>1500&&damage<2100&&idle>200&&idle<500);
const greeting=Array.from({length:5000},(_,i)=>i+1).find(id=>h.reactionKey(id,1,NaN,1000,false));
assert.ok(greeting);
reset(greeting);step(1,2);assert.equal(timers.size,1);
step(1,2);assert.equal(timers.size,1);fire();assert.equal(messages.length,1);assert.equal(messages[0][1],2);
fire();assert.equal(messages.length,1);
for(const reject of [
 ()=>dm.myProfile.allowBattleChatMessages=false,
 ()=>activeID=0,()=>activeID=greeting+1,()=>running=false,()=>competitive=false,
 ()=>battle.isFinishMoveActive=true,()=>battle.parent=null,()=>top.parent=null,
 ()=>black=true,()=>modal=true,()=>bubble=true,()=>languageMissing=true,
 ()=>dm.playersData[2].battlePlayerID=99,()=>battle.currentPlayerID=1,
 ()=>battle.currentTurn=2
]){
    reset(greeting);step(1,2);assert.equal(timers.size,1);reject();fire();assert.equal(messages.length,0);
}
reset(greeting);step(1,2);const stale=[...timers.keys()][0];step(2,1);assert.equal(timers.size,0);
callbacks.get(stale)();assert.equal(messages.length,0);
reset(0);step(1,2);assert.equal(timers.size,0); // ghost/replay/nonranked
reset(greeting);dm.myProfile.allowBattleChatMessages=false;step(1,2);assert.equal(timers.size,0);
reset(greeting);step(1,2);h.resetReaction();assert.equal(timers.size,0);
for(let id=1;id<=100;id++){
    reset(id);let turns=[];
    for(let turn=1;turn<=40;turn++){
        const prior=messages.length;
        step(turn,turn%2?2:1,turn%2?750:1000);fire();
        if(messages.length>prior)turns.push(turn);
    }
    assert.ok(turns.length<=2);
    for(let i=1;i<turns.length;i++)assert.ok(turns[i]-turns[i-1]>=4);
}
assert.ok(code.includes("expectedTop.sendMessageSuccess(message,expectedEnemy)"));
assert.ok(!code.includes("battle.activateTaunt("));
assert.ok(code.includes("resetReaction();\n        if(top)"));
assert.ok(nativePatch.includes("LocalArenaTurnClock.start(battle)")&&nativePatch.includes("method('BMScreenBattle','startNewTurn')"));
console.log("PASS 5000 match IDs: welcome",welcome,"damage reaction",damage,"idle",idle,"; localized native bubble, mute/scope/stale timer/cap guards; Android pending.");