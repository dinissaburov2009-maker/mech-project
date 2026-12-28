// Mechanically translated executed AS3 methods; NOT an AVM2 or Android test.
// Test clock and native profile/serialization are local synthetic fixtures.
const fs=require('fs'), assert=require('assert'), path=require('path');
const src=(n)=>fs.readFileSync(path.join(__dirname,'../scripts',n+'.as'),'utf8');
const env={now:1798274169+123,arena:false,replay:false,tutorial:false};
function int(v){return v|0;}int.MAX_VALUE=2147483647;
const Number_=Number;
function getDefinitionByName(name){return {gi:()=>({isTutorialActive:()=>env.tutorial})};}
const LocalArenaMatch={get active(){return env.arena;}};
const LocalArenaReplay={isPlaying:()=>env.replay};
const trace=()=>{};
function convert(name){
 let s=src(name).replace(/^package\s*\{/,'').replace(/import[^\n]*\n/g,'');
 s=s.replace(new RegExp('public class '+name+'\\s*\\{'),'').replace(/\}\s*\}\s*$/,'');
 // Closing braces above remove class/package only; AS closing method remains.
 s=s.replace(/(?:private|public) static const /g,'const ').replace(/(?:private|public) static var /g,'let ')
  .replace(/(?:private|public) static function /g,'function ')
  .replace(/:(?:Boolean|Number|String|Object|Array|Error|int|void|\*)(?=[,)=;\s{])/g,'')
  .replace(/([a-zA-Z_$][\w$]*(?:\.[\w$]+)*)\s+is\s+Number/g,'(typeof $1==="number")')
  .replace(/([a-zA-Z_$][\w$]*(?:\.[\w$]+)*)\s+is\s+String/g,'(typeof $1==="string")')
  .replace(/([a-zA-Z_$][\w$]*(?:\.[\w$]+)*)\s+is\s+Array/g,'Array.isArray($1)')
  .replace(/new Date\(\)\.time/g,'(env.now*1000)');
 const names=[...src(name).matchAll(/public static (?:function|const) (\w+)/g)].map(m=>m[1]);
 try{return eval('(function(){'+s+'\nreturn {'+names.join(',')+'};})()');}
 catch(e){throw Error(name+' translation failed: '+e.message); }
}
const OfflineTitanTickets=convert('OfflineTitanTickets');
const LocalTitanTicketLedger=convert('LocalTitanTicketLedger');
const B=convert('LocalTitanTicketBridge');
let n=0;
const ok=(v,msg)=>{assert(v,msg);n++};
const fixtures=JSON.parse(fs.readFileSync(path.join(__dirname,'../data/original_titan_tickets.json'))).rows;
const pick=(story,mode)=>Object.entries(fixtures[story]).find(([id,nums])=>nums[mode]>0).map((a,i)=>i===0?Number(a):a);
let dm,p,root,flag,location,story,mode,slot;
function reset(s=0,m=0){
 env.now=1798274169+123;env.arena=env.replay=env.tutorial=false;
 story=s;mode=m;slot=6;[location]=pick(s,m);flag='c';
 root={profile:{missionID:0,mission_layout:""},mechLocalClan:{version:1,createdAt:1798270000,name:'test clan',members:[]}};
 p={currentStoryID:story,currentMissionSlot:slot,currentMissionMode:mode,missionID:slot+1,mission_layout:'M1_3',mission_progress:[],mission_playerPosition:9,mission_startingPosition:9,XP:1000,missionsCompleted:2,level:15,getCurrentMissionProgress:()=>flag};
 root.mechCampaignResume={version:1,id:p.missionID,story,slot,mode};
 dm={myProfile:p,guestSharedObject:{data:root},LOCAL_PLAYER_ID:1,player1PlayerID:1,raidData:{isRaidInProgress:()=>false},singlePlayerM:{getSpecificMissionDB:()=>({type:1,subType:1,chapterID:1,campaignID:location})}};
}
function nativeSave(){
 const f=story===0?['mapProgress','mapProgressHard','mapProgressInsane']:story===1?['mapProgress1Normal','mapProgress1Hard','mapProgress1Insane']:['mapProgress3Normal','mapProgress3Hard','mapProgress3Insane'];
 const arr=[];arr[slot]=flag;
 root.profile={missionID:p.missionID,mission_layout:p.mission_layout,currentStoryID:story,currentMissionSlot:slot,currentMissionMode:mode,XP:p.XP,missionsCompleted:p.missionsCompleted,[f[mode]]:arr};
 B.beforeNativeSave(dm);
}
const key='mechLocalTitanTicketProgress';
function stageWin(){
 const mark={profile:p,story,slot,xp:p.XP};p.XP+=150;p.missionsCompleted++;flag='v';
 const reward={xp:150,clanBossTickets:0};B.stageWin(dm,mark,reward);return reward;
}
for(const s of [0,1,3])for(const m of [0,1,2]){
 reset(s,m);const expected=OfflineTitanTickets.amount(story,location,mode);
 ok(expected>0);ok(B.preview(dm,story,location,mode)===expected);
 B.beginCreated(dm);let active=root[key].ledger.active;ok(active.amount===expected);
 nativeSave();ok(root[key].ledger.active.id===active.id);
 B.beginCreated(dm);ok(root[key].ledger.active.id===active.id,'duplicate create refused');
 let reward=stageWin();ok(reward.clanBossTickets===expected);ok(root[key].ledger.tickets===0,'not credited before native save');
 nativeSave();ok(root[key].ledger.tickets===expected);ok(root[key].ledger.active===null);
 nativeSave();ok(root[key].ledger.tickets===expected,'duplicate save');
 p.missionID=0;p.mission_layout='';nativeSave(); // original exitScreenSub saves cleared mission
 flag='r';p.missionID=slot+1;p.mission_layout='M1_3';B.beginCreated(dm);
 ok(root[key].ledger.active.id===active.id+1,'real replay reserves new serial');nativeSave();reward=stageWin();nativeSave();
 ok(root[key].ledger.tickets===2*expected);ok(reward.clanBossTickets===expected);
}
reset();B.beginCreated(dm);nativeSave();flag='x';nativeSave();ok(root[key].ledger.active===null&&root[key].ledger.tickets===0,'abort');
reset();B.beginCreated(dm);nativeSave();flag='v';nativeSave();ok(root[key].ledger.active===null&&root[key].ledger.tickets===0,'unproved terminal/replay abort');
reset();B.beginCreated(dm);nativeSave();p.XP+=1;let r=stageWin();ok(r.clanBossTickets===0);nativeSave();ok(root[key].ledger.tickets===0,'bad XP proof');
reset();B.beginCreated(dm);nativeSave();env.now+=3*86400;r=stageWin();ok(r.clanBossTickets===0);nativeSave();ok(root[key].ledger.tickets===0,'inactive date');
reset();B.beginCreated(dm);nativeSave();r=stageWin();env.now+=4*86400;nativeSave();ok(root[key].ledger.tickets===0,'cycle crossing');
reset();B.beginCreated(dm);nativeSave();env.now+=86400;nativeSave();env.now-=86400;r=stageWin();ok(r.clanBossTickets===0,'clock reverse');nativeSave();ok(root[key].ledger.tickets===0);
reset();p.level=14;B.beginCreated(dm);ok(root[key].ledger.active!=null,'original member has no XP gate');ok(B.preview(dm,story,location,mode)>0);
reset();env.arena=true;B.beginCreated(dm);ok(!root[key]);
reset();env.replay=true;B.beginCreated(dm);ok(!root[key]);
reset();env.tutorial=true;B.beginCreated(dm);ok(!root[key]);
reset();dm.raidData.isRaidInProgress=()=>true;B.beginCreated(dm);ok(!root[key]);
reset();delete root.mechLocalClan;B.beginCreated(dm);ok(!root[key]);
reset();const prior=B.backup(dm);B.beginCreated(dm);ok(root[key]);B.restore(dm,prior);ok(!root[key],'team rollback');
reset();B.beginCreated(dm);nativeSave();root[key].ledger.tickets=2999;r=stageWin();nativeSave();ok(root[key].ledger.tickets===3000);ok(r.clanBossTickets===1);ok(B.preview(dm,story,location,mode)===0);
ok(B.clockAt(1798187769)===null);ok(B.clockAt(1798274169).phase===0);ok(B.clockAt(1798274169+3*86400).phase===3);ok(B.clockAt(1798274169+4*86400).cycle===1);
console.log('PASS',n,'executed translated-source assertions; synthetic fixtures, no Android/AVM2.');
