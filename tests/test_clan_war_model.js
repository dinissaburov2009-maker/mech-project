// Source translation of actual pure AS methods. No native engine/network.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.resolve(__dirname,'..');
function trans(file,names){
 let s=fs.readFileSync(file,'utf8').replace(/package\s*\{\s*public\s+class\s+LocalClanWarModel\s*\{/,'').replace(/\}\s*\}\s*$/,'');
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,'const $1')
 .replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)')
 .replace(/for each\((\w+) in ([^)]+)\)/g,'for ($1 of $2)')
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object|String)=/g,',$1=')
 .replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")')
 .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/catch\((\w+):Error\)/g,'catch($1)').replace(/\bint\(/g,'Math.trunc(');
 return vm.runInNewContext(s+'\n({'+names.join(',')+'})')
}
const api=trans(path.join(root,"scripts/LocalClanWarModel.as"),["settings","validSettings","clockAt","team","validTeam","verifyRoster","estimate","fresh","valid","observe","reserve","finish","abandon","summary","validSummary","displayScore","selectionValid","prizePreview"]);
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
const h=[1000,1000,1000],z=[0,0,0];
eq(api.estimate(team.caps,h,h,h,z,"win",cfg).score,1431);
eq(api.estimate(team.caps,h,z,h,h,"loss",cfg).score,0);
eq(api.estimate(team.caps,h,z,h,[0,1000,1000],"loss",cfg).score,357);
eq(api.estimate(team.caps,h,[500,0,0],h,z,"win",cfg).score,1132);
eq(api.estimate(team.caps,h,h,h,[0,0,0],"quit",cfg).score,0);
eq(api.estimate(team.caps,h,h,h,h,"win",cfg),null);
eq(api.estimate(team.caps,h,h,h,[0,0,1],"win",cfg),null);
eq(api.estimate(team.caps,[1000,1000],z,h,z,"loss",cfg),null);
const A="owner",B="enemy-1",D=86400000,anchor=1797928569000;
const clock=day=>api.clockAt(anchor+(day-1)*D,anchor);
const allies=[{id:A,kind:"local-owner",team},...Array.from({length:4},(_,i)=>({id:"ally-"+(i+1),kind:"local-bot",team}))];
const enemies=Array.from({length:5},(_,i)=>({id:"enemy-"+(i+1),kind:"local-bot",team}));
const fresh=()=>api.fresh(cfg,clock(1),"local-clan-1",A,50,true,allies,enemies,"D");
let s=fresh();ok(api.valid(s));ok(api.verifyRoster(s,items));
const lowered=copy(items);lowered[100].powerRating=69;ok(!api.verifyRoster(s,lowered));
bad(()=>api.fresh(cfg,clock(4),"local-clan-1",A,50,true,allies,enemies,"D"));
bad(()=>api.fresh(cfg,clock(1),"local-clan-1",A,49,true,allies,enemies,"D"));
bad(()=>api.fresh(cfg,clock(1),"local-clan-1",A,50,false,allies,enemies,"D"));
bad(()=>api.fresh(cfg,clock(1),"local-clan-1",A,50,true,allies.slice(0,4),enemies,"D"));
eq(api.reserve(s,clock(3),A,B,"native-player"),null);
eq(api.reserve(s,clock(4),A,"ally-1","native-player"),null);
eq(api.reserve(s,clock(4),A,B,"native-npc"),null);
function act(state,day,actor,target,outcome="win",ownEnd=h,enemyEnd=z){
 const route=actor===A?"native-player":"native-npc",before=JSON.stringify(state);
 let x=api.reserve(state,clock(day),actor,target,route);ok(x);eq(JSON.stringify(state),before);
 // Native terminal proof fixture: all three slots, same immutable ticket.
 let terminal={...x.ticket,nativeVerified:true,outcome,ownStart:h,ownEnd,enemyStart:h,enemyEnd};
 const old=JSON.stringify(x.state);
 eq(api.finish(x.state,x.ticket,{...terminal,scope:"arena"},),null);
 eq(api.finish(x.state,x.ticket,{...terminal,nativeVerified:false}),null);
 let done=api.finish(copy(x.state),x.ticket,terminal);ok(done);
 eq(JSON.stringify(x.state),old);eq(api.finish(done.state,x.ticket,terminal),null);
 return [copy(done.state),done.result.score];
}
// Best per defender and round, not sum of multiple attackers.
// Owner and ally each hit target enemy-1, only stronger result counts.
let score;[s,score]=act(s,4,A,B,"loss",z,[0,1000,1000]);eq(score,357);
[s,score]=act(s,4,"ally-1",B);eq(score,1431);
eq(api.summary(s).roundScores[0],[1431,0]);
eq(api.summary(s).personal,357);
eq(api.reserve(s,clock(4),A,B,"native-player"),null);
[s]=act(s,4,A,"enemy-2");
[s]=act(s,5,A,"enemy-3");
eq(api.reserve(s,clock(5),A,"enemy-4","native-player"),null);
[s]=act(s,5,"enemy-1","ally-1","loss",z,[0,1000,1000]);
eq(api.summary(s).roundScores[0],[4293,357]);
// Round 2 resets attacks, same defender legal again.
[s]=act(s,6,A,B);
[s]=act(s,6,"enemy-1",A,"loss",z,[0,1000,1000]);
eq(api.summary(s).roundScores[1],[1431,357]);
eq(api.summary(s).outcome,"unresolved");
eq(api.prizePreview(s),null);
s=api.observe(s,clock(8));ok(s.closed);eq(api.summary(s).outcome,"win");
const personal=357+1431+1431+1431;
eq(api.summary(s).personal,personal);
eq(api.prizePreview(s),{scope:"local-clan-war-v1",provenance:"local-preview",box:901,tier:"C",clanCoins:Math.floor(personal*.002)*2,claimable:false,week:0});
eq(api.reserve(s,clock(8),A,B,"native-player"),null);
// Altering just saved score or frozen caps cannot produce valid evidence.
let edited=copy(s);edited.attacks[0].score++;ok(!api.valid(edited));
edited=copy(s);edited.allies[0].team.caps[0]++;ok(!api.verifyRoster(edited,items));
// Cold pending pin across round reset and missed weeks. No score for abandon.
s=fresh();let a=api.reserve(s,clock(4),A,B,"native-player");ok(a);
let pinned=api.observe(copy(a.state),clock(15));eq(pinned.week,0);eq(pinned.clockWeek,2);eq(pinned.day,4);
eq(api.reserve(pinned,clock(15),A,"enemy-2","native-player"),null);
let abandoned=api.abandon(pinned,a.ticket);ok(abandoned.state.closed);eq(abandoned.result.score,0);eq(api.summary(abandoned.state).outcome,"unresolved");
eq(api.prizePreview(abandoned.state),null);eq(api.abandon(abandoned.state,a.ticket),null);
// Clock rollback never reopens an earlier phase or repays an attack.
s=fresh();[s]=act(s,6,A,B);s=api.observe(s,clock(4));eq(s.day,6);
eq(api.reserve(s,clock(4),A,B,"native-player"),null);
// Only player battles => no fake enemy defeat/prize.
s=fresh();[s]=act(s,4,A,B);[s]=act(s,6,A,B);s=api.observe(s,clock(8));
eq(api.summary(s).outcome,"unresolved");eq(api.prizePreview(s),null);
// Full local loss: base box, floor personal score*ratio, not a grant.
s=fresh();for(const day of [4,6]){
 [s]=act(s,day,A,B,"loss",z,[0,1000,1000]);
 [s]=act(s,day,"enemy-1",A);
}
s=api.observe(s,clock(8));eq(api.summary(s).outcome,"loss");
eq(api.prizePreview(s),{scope:"local-clan-war-v1",provenance:"local-preview",box:900,tier:"D",clanCoins:1,claimable:false,week:0});
// Native ties unresolved by local policy rather than grant an assumed win.
s=fresh();for(const day of [4,6]){[s]=act(s,day,A,B);[s]=act(s,day,"enemy-1",A);}
s=api.observe(s,clock(8));eq(api.summary(s).outcome,"tie");eq(api.prizePreview(s),null);
// Player may change offensive builds between attacks; defense cap remains
// frozen, alternative actual catalog projection is pinned in the ticket.
s=fresh();let alt=copy(single);alt[8]=[0,0];const offense=api.team([alt,alt,alt],items,cfg);
a=api.reserve(s,clock(4),A,B,"native-player",offense);ok(a);eq(a.ticket.actorTeam,offense.signature);
eq(a.state.allies[0].team.signature,team.signature);eq(a.ticket.offense,offense);ok(api.verifyRoster(a.state,items));
eq(api.reserve(s,clock(4),"ally-1",B,"native-npc",offense),null);
let ret=api.finish(a.state,a.ticket,{...a.ticket,nativeVerified:true,outcome:"win",ownStart:h,ownEnd:h,enemyStart:h,enemyEnd:z});
ok(ret);eq(ret.state.attacks[0].offense,offense);eq(api.summary(ret.state).allyCap,5*1431);
// Display source evidence, never present an unplayed round as a defeated clan.
s=fresh();let display=api.summary(s);
ok(api.validSummary(display));eq(api.displayScore(display,0,1),{label:"—",fill:0,status:"not-played"});
eq(api.displayScore(display,1,3),{label:"—",fill:0,status:"not-played"});
[s]=act(s,4,A,B,"loss",z,h);display=api.summary(s);ok(api.validSummary(display));
eq(api.displayScore(display,0,1),{label:"0%",fill:0,status:"observed"});
eq(api.displayScore(display,1,1),{label:"—",fill:0,status:"not-played"});
eq(api.displayScore(display,0,3),{label:"PARTIAL",fill:0,status:"partial"});
[s]=act(s,6,A,B);display=api.summary(s);ok(api.validSummary(display));
eq(api.displayScore(display,0,2),{label:"20%",fill:.2,status:"observed"});
eq(api.displayScore(display,0,3),{label:"10%",fill:.1,status:"observed"});
s=api.observe(s,clock(8));display=api.summary(s);eq(display.outcome,"unresolved");ok(api.validSummary(display));
eq(api.displayScore(display,1,3),{label:"—",fill:0,status:"not-played"});
for(const bad of [null,{}, {...display,roundScores:null}, {...display,roundScores:[{},[0,0]]}, {...display,battleCounts:[{},[1,0]]}, {...display,battleCounts:[[0,0],[0,0]]}, {...display,allyRatio:NaN}, {...display,allyRatio:1}, {...display,personal:18000000}, {...display,ownerBattles:6}, {...display,outcome:"win"}]){
 ok(!api.validSummary(bad));eq(api.displayScore(bad,0,1),null);
}
eq(api.displayScore(display,2,1),null);eq(api.displayScore(display,0,0),null);eq(api.displayScore(display,1,4),null);
s=fresh();a=api.reserve(s,clock(4),A,B,"native-player");ret=api.abandon(a.state,a.ticket);display=api.summary(ret.state);
eq(api.displayScore(display,0,1),{label:"—",fill:0,status:"not-played"});ok(api.validSummary(display));
// A still-open opponent preview crossing round boundaries must not start
// an unintended battle; same displayed opponent in same round remains valid.
s=api.observe(fresh(),clock(4));let selected={week:s.week,round:1,index:0,id:s.enemies[0].id,signature:s.enemies[0].team.signature};
ok(api.selectionValid(s,s.clan,selected));ok(api.selectionValid(api.observe(s,clock(5)),s.clan,selected));
for(const bad of [{...selected,week:1},{...selected,round:2},{...selected,id:"enemy-2"},{...selected,index:1},{...selected,index:100},{...selected,signature:"stale"},null])ok(!api.selectionValid(s,s.clan,bad));
ok(!api.selectionValid(s,"some-other-clan",selected));ok(!api.selectionValid(api.observe(s,clock(6)),s.clan,selected));
a=api.reserve(s,clock(4),A,B,"native-player");ok(!api.selectionValid(a.state,s.clan,selected));ret=api.abandon(a.state,a.ticket);ok(!api.selectionValid(ret.state,s.clan,selected));
console.log("PASS",n,"local Clan War source checks: native captured settings, exact per-mech PR cap, two rounds and 3 attacks, per-target best, actual-three-slot score hypothesis, no fake winner/prize, cold/rollback/abandon/invalid score protections.");
