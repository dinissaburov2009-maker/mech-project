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
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object)=/g,',$1=')
 .replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")')
 .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/\bint\(/g,'Math.trunc(');
 return vm.runInNewContext(s+'\n({'+names.join(',')+'})',env);
}
const pfile=fs.existsSync(path.join(root,'scripts/LocalRaidProgress.as'))?path.join(root,'scripts/LocalRaidProgress.as'):path.join(root,'../durable/scripts/LocalRaidProgress.as');
const p=trans(pfile,'LocalRaidProgress',['fresh','valid','total','observe','reserve','finish']);
const api=trans(path.join(root,'scripts/LocalRaidSettlementDraft.as'),'LocalRaidSettlementDraft',['fresh','valid','badge','freeze','pending','claim'],{LocalRaidProgress:p});
const f=JSON.parse(fs.readFileSync(path.join(root,'data/raid_weekly_settlement_public_2018.json'),'utf8'));
const c=x=>JSON.parse(JSON.stringify(x));let checks=0;function eq(a,b){checks++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}function bad(fn){checks++;assert.throws(fn)}
let ledger=p.fresh(0,0);
// Synthetic partition of the observed total, not original scores. 
const scores=[1300,2600,4200,3000,1617,1667];eq(scores.reduce((a,b)=>a+b),f.settled.score);
for(let i=0;i<6;i++){let t=p.reserve(ledger,'map-'+i);p.finish(ledger,t,true,scores[i],true);if(i<5)p.observe(ledger,0,i+1);}
const row={week:0,score:f.settled.score,tier:6,rank:f.settled.rank,gold:f.settled.gold,tokens:f.settled.tokens,policy:'fixture-2018',provenance:'local-final-policy',final:true};
let st=api.fresh();bad(()=>api.freeze(st,ledger,row));p.observe(ledger,0,6);eq(p.reserve(ledger,'closed'),null);
const orig=JSON.stringify(st),lOrig=JSON.stringify(ledger);
let frozen=api.freeze(st,ledger,row);eq(JSON.stringify(st),orig);eq(JSON.stringify(ledger),lOrig);
let pending=api.pending(frozen);eq(pending.badge,{kind:'top',value:500});eq(pending.rank,116);
let repriced=api.freeze(frozen,ledger,{...row,rank:f.post_claim_leaderboard.rank,gold:f.post_claim_leaderboard.gold});eq(repriced,frozen);
const wallet={gold:f.wallet_observation.gold_before,tokens:100,tokens_bonus:10,XP:55,clanCoins:8,inventory:['keep']};
eq(api.claim(frozen,wallet,'foreign'),null);const before=JSON.stringify(frozen),wBefore=JSON.stringify(wallet);
const tx=api.claim(frozen,wallet,pending.key);eq(JSON.stringify(frozen),before);eq(JSON.stringify(wallet),wBefore);
eq(tx.wallet.gold, f.wallet_observation.gold_after);eq(tx.wallet.tokens,250);eq(tx.wallet.tokens_bonus,160);eq(tx.wallet.XP,55);eq(tx.wallet.clanCoins,8);eq(tx.wallet.inventory,['keep']);eq(tx.displayOnly,true);eq(tx.network,false);
eq(api.pending(tx.state),null);eq(api.claim(tx.state,tx.wallet,pending.key),null);
// commit failure leaves retryable old pair; restored successful pair cannot replay 
eq(api.claim(c(frozen),c(wallet),pending.key).wallet,tx.wallet);
eq(api.claim(c(tx.state),c(tx.wallet),pending.key),null);
p.observe(ledger,1,0);eq(api.freeze(tx.state,ledger,row),tx.state);
eq(api.freeze(api.fresh(),ledger,row),frozen); // archived offline settlement only with final row available
for(const x of [{...row,score:1},{...row,tier:5},{...row,provenance:'preview'},{...row,final:false},{...row,gold:-1},{...row,rank:0},{...row,tokens:null}])bad(()=>api.freeze(api.fresh(),ledger,x));
for(const [rank,value] of [[1,3],[3,3],[4,10],[11,50],[51,100],[101,500],[501,1000],[1000,1000]])eq(api.badge(rank,6),{kind:'top',value});
eq(api.badge(1001,4),{kind:'tier',value:4});
bad(()=>api.claim(frozen,{...wallet,gold:2147483647},pending.key));bad(()=>api.claim(frozen,{...wallet,tokens_bonus:2147483647},pending.key));
let edited=c(frozen);edited.entries[0].gold++;eq(api.valid(edited),false);bad(()=>api.claim(edited,wallet,pending.key));
console.log('PASS '+checks+' weekly settlement/claim assertions; historical rank 116 award frozen, no rollover wallet credit, no duplicate after restart, current tie change excluded, native badge buckets. Source-only, no native activation.');
