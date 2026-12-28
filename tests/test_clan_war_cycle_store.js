// Source translation of actual pure AS methods. No native engine/network.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.resolve(__dirname,'..');
function trans(file,names,env={}){
 let s=fs.readFileSync(file,'utf8') .replace(/package\s*\{\s*public\s+class\s+\w+\s*\{/,'').replace(/\}\s*\}\s*$/,'');
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,'const $1').replace(/\b(?:public|private) static var (\w+):\w+/g,'let $1').replace(/\s+as Array/g,'')
 .replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)')
 .replace(/for each\((\w+) in ([^)]+)\)/g,'for ($1 of $2)')
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object|String)=/g,',$1=')
 .replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")')
 .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/catch\((\w+):Error\)/g,'catch($1)').replace(/\bint\(/g,'Math.trunc(');
 return vm.runInNewContext(s+'\n({'+names.join(',')+'})',env)
}
const api=trans(path.join(root,"scripts/LocalClanWarModel.as"),["SCOPE","POLICY","settings","validSettings","clockAt","team","validTeam","verifyRoster","estimate","fresh","valid","observe","reserve","finish","abandon","summary","validSummary","displayScore","prizePreview"]);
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
const cycle=trans(path.join(root,"scripts/LocalClanWarCycle.as"),["KEY","fresh","valid","matchesBase","observe","register","updateDefense","reserve","finish","abandon"],{LocalClanWarModel:api});
const storage=()=>trans(path.join(root,"scripts/LocalClanWarDurableStore.as"),["current","initialize","commit"],{LocalClanWarCycle:cycle});
let storeAPI=storage();
const A="owner",B="enemy-1",D=86400000,anchor=1797928569000;
const day=d=>anchor+(d-1)*D;
const allies=[{id:A,kind:"local-owner",team},...Array.from({length:4},(_,i)=>({id:"ally-"+(i+1),kind:"local-bot",team}))];
const enemies=Array.from({length:5},(_,i)=>({id:"enemy-"+(i+1),kind:"local-bot",team}));
const baseline={profile:{missionID:0,mission_layout:"",gold:123,tokens:456,clanCoins:10},mechLocalClan:{version:1},mechLocalRaidWeeklyV1:{pending:null},mechLocalArena:{wins:12},inventory:[1,2,3]};
function mock(raw=baseline){
 return {data:copy(raw),disk:copy(raw),calls:0,status:"flushed",flush(){this.calls++;
 if(this.status==="throw")throw Error("disk uncertain");
 if(this.status==="flushed")this.disk=copy(this.data);
 return this.status;}};
}
let st=mock();const initial=cycle.fresh(A,anchor,day(1),cfg);
ok(storeAPI.initialize(st,initial));eq(st.calls,1);eq(storeAPI.initialize(st,initial),false);
const untouched=()=>{for(const k of Object.keys(baseline))eq(st.data[k],baseline[k]);};
untouched();let s=storeAPI.current(st);eq(s.current,null);
let j=cycle.register(s,day(1),"clan-one",50,true,allies,enemies,"D");ok(j);eq(s.current,null);
ok(storeAPI.commit(st,j));eq(st.calls,2);eq(storeAPI.commit(st,j),false);
s=storeAPI.current(st);eq(cycle.register(s,day(2),"clan-two",50,true,allies,enemies,"D"),null);
let defense=copy(single);defense[8]=[0,0];const newTeam=api.team([defense,defense,defense],items,cfg);
let update=cycle.updateDefense(s,day(2),"clan-one",50,true,newTeam);ok(update);
ok(storeAPI.commit(st,update));s=storeAPI.current(st);eq(s.current.allies[0].team.signature,newTeam.signature);eq(s.current.enemies,enemies);
eq(cycle.updateDefense(s,day(4),"clan-one",50,true,team),null);
let start=cycle.reserve(s,day(4),"clan-one",A,B,"native-player",team);ok(start);
eq(s.current.pending,null);ok(storeAPI.commit(st,start));
const calls=st.calls;eq(storeAPI.commit(st,start),false);eq(st.calls,calls);
s=storeAPI.current(st);ok(s.current.pending);eq(cycle.reserve(s,day(4),"clan-two",A,"enemy-2","native-player"),null);
const h=[1000,1000,1000],z=[0,0,0],terminal={...start.result,outcome:"win",nativeVerified:true,ownStart:h,ownEnd:h,enemyStart:h,enemyEnd:z};
const stale=cycle.observe(s,day(5));
let result=cycle.finish(s,day(5),start.result,terminal);ok(result);eq(s.current.attacks.length,0);
ok(storeAPI.commit(st,result));eq(storeAPI.commit(st,stale),false);eq(storeAPI.commit(st,result),false);
s=storeAPI.current(st);eq(s.current.attacks.length,1);eq(s.current.pending,null);untouched();
// Cold reload persisted state: same week consumed attack and older revision.
st=mock(st.disk);s=storeAPI.current(st);eq(s.current.attacks[0].score,1431);
eq(cycle.reserve(s,day(5),"clan-one",A,B,"native-player"),null);
let pin=cycle.reserve(s,day(6),"clan-one",A,B,"native-player");ok(pin);ok(storeAPI.commit(st,pin));
s=storeAPI.current(st);
let advance=cycle.observe(s,day(22));ok(storeAPI.commit(st,advance));s=storeAPI.current(st);
eq(s.clockWeek,3);eq(s.current.week,0);eq(s.current.day,6);
eq(cycle.register(s,day(22),"clan-two",50,true,allies,enemies,"S"),null);
eq(cycle.abandon(s,day(22),pin.result,false),null);
let abandoned=cycle.abandon(s,day(22),pin.result,true);ok(storeAPI.commit(st,abandoned));
s=storeAPI.current(st);ok(s.current.closed);eq(s.current.attacks.length,2);
let next=cycle.register(s,day(22),"clan-two",50,true,allies,enemies,"S");ok(next);ok(storeAPI.commit(st,next));s=storeAPI.current(st);
eq(s.lastRegistered,3);eq(s.current.clan,"clan-two");eq(s.lastWar.week,0);eq(s.lastWar.summary.outcome,"unresolved");eq(s.lastWar.prize,null);
eq(cycle.register(s,day(1),"clan-three",50,true,allies,enemies,"D"),null);untouched();
// Raw campaign active blocks War commit, preserving unrelated state.
let pending=cycle.observe(s,day(23));st.data.profile.missionID=234;st.data.profile.mission_layout="keep";
let old=JSON.stringify(st.data);bad(()=>storeAPI.commit(st,pending));eq(JSON.stringify(st.data),old);
st.data.profile=copy(baseline.profile);ok(storeAPI.commit(st,pending));
// Uncertain flush restores memory, then quarantines further writes until
// process reload, never retries the same proposal or claims a reward.
s=storeAPI.current(st);pending=cycle.observe(s,day(24));old=JSON.stringify(st.data);st.status="pending";
bad(()=>storeAPI.commit(st,pending));eq(JSON.stringify(st.data),old);
const attempted=st.calls;st.status="flushed";bad(()=>storeAPI.commit(st,pending));eq(st.calls,attempted);
// A cold process/new native store session reconciles last actually committed pair.
st=mock(st.disk);storeAPI=storage();s=storeAPI.current(st);ok(storeAPI.commit(st,cycle.observe(s,day(24))));
s=storeAPI.current(st);eq(s.clockDay,3);untouched();
let malformed=copy(st.disk);malformed[cycle.KEY].current.pending={scope:"arena"};let m=mock(malformed);
bad(()=>storeAPI.current(m));eq(m.calls,0);eq(storeAPI.initialize(m,initial),false);
// Cold AMF can reorder two copies of the same captured configuration.
let reordered=copy(s);reordered.current.settings=Object.fromEntries(Object.entries(reordered.current.settings).reverse());
ok(cycle.valid(reordered));
ok(cycle.matchesBase(reordered,cycle.observe(reordered,day(24))));
// Archive shape checked before access by stock Last War. A malformed
// archived summary must not reset or silently reclassify the save.
ok(cycle.valid(s));ok(api.validSummary(s.lastWar.summary));
for(const patch of [{roundScores:null},{battleCounts:[[0,0],[0,0]]},{allyRatio:1},{outcome:"win"},{ownerBattles:6}]){
 const tampered=copy(s);Object.assign(tampered.lastWar.summary,patch);
 ok(!cycle.valid(tampered));let cold=mock({...baseline,[cycle.KEY]:tampered});let before=JSON.stringify(cold.data);
 bad(()=>storeAPI.current(cold));eq(cold.calls,0);eq(JSON.stringify(cold.data),before);
}
console.log("PASS",n,"cycle and one-root store checks: no same-week rejoin, prep defense update, stale proposal, cold resume, missed weeks, confirmed abandonment, active campaign isolation and uncertain-flush quarantine. No actual AIR or wallet reward.");
