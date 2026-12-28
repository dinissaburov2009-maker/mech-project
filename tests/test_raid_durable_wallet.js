// Run actual pure AS source methods via lightweight source translation.
// Older public fixture tests flow invariants, not current prize formula.
const fs=require('fs'),assert=require('assert'),vm=require('vm'),path=require('path');
const root=path.resolve(__dirname,'..');
function trans(file,cls,names,env={}){
 let s=fs.readFileSync(file,'utf8').replace(new RegExp('package\\s*\\{\\s*public\\s+class\\s+'+cls+'\\s*\\{'),'').replace(/\}\s*\}\s*$/,'');
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,'const $1')
 .replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)')
 .replace(/for each\((\w+) in ([^)]+)\)/g,'for ($1 of $2)')
 .replace(/catch\((\w+):Error\)/g,'catch($1)')
 .replace(/\bprivate static var (\w+):\w+/g,"let $1").replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object|String)=/g,',$1=')
 .replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")')
 .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/\bint\(/g,'Math.trunc(');
 return vm.runInNewContext(s+'\n({'+names.join(',')+'})',env);
}
const F=name=>path.join(root,"scripts",name+".as");
const progress=trans(F("LocalRaidProgress"),"LocalRaidProgress",["fresh","valid","reserve","finish","observe","total"]);
const evidence=trans(F("LocalRaidBattleReportEvidence"),"LocalRaidBattleReportEvidence",["validSummary","summarize"]);
const estimator=trans(F("LocalRaidScoreEstimator"),"LocalRaidScoreEstimator",["estimate","validPolicy"],{LocalRaidBattleReportEvidence:evidence});
const settlement=trans(F("LocalRaidSettlementDraft"),"LocalRaidSettlementDraft",["fresh","freeze","pending","claim"],{LocalRaidProgress:progress});
const api=trans(F("LocalRaidBenchmarkPolicy"),"LocalRaidBenchmarkPolicy",["scorePolicy","estimate","preview","settlementRow"],{LocalRaidScoreEstimator:estimator,LocalRaidProgress:progress});

const walletApi=()=>trans(F("LocalRaidDurableWallet"),"LocalRaidDurableWallet",["saveBonus","restoreBonus","pending","claim"],{LocalRaidSettlementDraft:settlement});
let n=0;function eq(a,b){n++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}function bad(f){n++;assert.throws(f)}
const policy="raid-local-merit-v1";
function fixture(){
  const p=progress.fresh(7,0),t=progress.reserve(p,"map-1");
  progress.finish(p,t,true,1300,true);progress.observe(p,7,6);
  const state=settlement.freeze(settlement.fresh(),p,api.settlementRow(p,7,policy));
  const live={gold:120,tokens:50,tokens_bonus:10};
  const data={profile:{...live,XP:123,level:5},items:[{id:7}],mechLocalRaidSettlementV1:state,other:{v:1}};
  let flushed=null,calls=0;
  let store={data,flush(){calls++;flushed=JSON.parse(JSON.stringify(data));return "flushed"}};
  return {live,store,key:settlement.pending(state).key,disk:()=>flushed,calls:()=>calls};
}
let w=walletApi(),f=fixture(),before=JSON.parse(JSON.stringify(f.store.data)),receipt=w.claim(f.store,f.live,f.key);
eq(f.calls(),1);eq(f.live,receipt.wallet);eq(f.disk().profile,{...receipt.wallet,XP:123,level:5});
eq(f.disk().mechLocalRaidSettlementV1,receipt.state);
eq(f.disk().items,before.items);eq(f.disk().other,before.other);
eq(w.claim(f.store,f.live,f.key),null);eq(f.calls(),1);
let reloaded=JSON.parse(JSON.stringify(f.disk()));let ram={gold:reloaded.profile.gold,tokens:reloaded.profile.tokens,tokens_bonus:0};
w=walletApi();eq(w.restoreBonus(reloaded.profile,ram),true);eq(ram,receipt.wallet);
eq(w.claim({data:reloaded,flush(){throw Error("must not flush")}},ram,f.key),null);
let rebuilt={gold:ram.gold,tokens:ram.tokens};ram.tokens-=1;ram.tokens_bonus-=1;
rebuilt.tokens=ram.tokens;w.saveBonus(rebuilt,ram);eq(rebuilt.tokens_bonus,ram.tokens_bonus);
eq(w.restoreBonus({gold:1,tokens:3},{gold:1,tokens:3,tokens_bonus:0}),false);
bad(()=>w.restoreBonus({tokens:3,tokens_bonus:4},{tokens:3,tokens_bonus:0}));
bad(()=>w.saveBonus({gold:1,tokens:3},{gold:1,tokens:4,tokens_bonus:0}));
for (let field of ["gold","tokens","tokens_bonus"]){
  w=walletApi();f=fixture();f.live[field]++;let snap=JSON.stringify(f.store.data);
  bad(()=>w.claim(f.store,f.live,f.key));eq(JSON.stringify(f.store.data),snap);eq(f.calls(),0);
}
for (const mode of ["pending","throw"]){
  w=walletApi();f=fixture();const snap=JSON.stringify(f.store.data),live=JSON.stringify(f.live);
  f.store.flush=()=>{if(mode==="throw")throw Error("disk");return "pending"};
  bad(()=>w.claim(f.store,f.live,f.key));eq(JSON.stringify(f.store.data),snap);eq(JSON.stringify(f.live),live);
  bad(()=>w.claim(f.store,f.live,f.key));
}
w=walletApi();f=fixture();eq(w.claim(f.store,f.live,"wrong"),null);eq(f.calls(),0);
w=walletApi();f=fixture();delete f.store.data.profile.tokens_bonus;
bad(()=>w.claim(f.store,f.live,f.key));eq(f.calls(),0);
w=walletApi();f=fixture();f.live.gold=f.store.data.profile.gold=2147483647;
bad(()=>w.claim(f.store,f.live,f.key));eq(f.calls(),0);
w=walletApi();f=fixture();delete f.store.data.mechLocalRaidSettlementV1;bad(()=>w.claim(f.store,f.live,f.key));
w=walletApi();f=fixture();f.store.data.mechLocalRaidSettlementV1.entries[0].gold++;
bad(()=>w.claim(f.store,f.live,f.key));eq(f.calls(),0);
// A post-commit RAM setter failure must not undo the durable claimed pair.
w=walletApi();f=fixture();Object.defineProperty(f.live,"gold",{get:()=>120,set:()=>{throw Error("RAM setter")}});
bad(()=>w.claim(f.store,f.live,f.key));eq(f.calls(),1);eq(f.disk().mechLocalRaidSettlementV1.entries[0].claimed,true);
eq(f.disk().profile.gold,10120);bad(()=>w.claim(f.store,f.live,f.key));
console.log("Raid durable wallet",n,"source-translation assertions PASS (no native activation)");
