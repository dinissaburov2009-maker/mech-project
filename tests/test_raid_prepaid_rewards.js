// Mechanical syntax translation of the actual AS class; WeakMap preserves
// exact object identity. No currency mutation or armed native popup here.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
let s=fs.readFileSync(path.resolve(__dirname,'../scripts/LocalRaidPrepaidRewards.as'),'utf8');
s=s.replace(/package\s*\{\s*import flash.utils.Dictionary;\s*public class LocalRaidPrepaidRewards\s*\{/,'').replace(/\}\s*\}\s*$/,'');
s=s.replace(/\bprivate static var (\w+):\w+/g,'let $1').replace(/\bprivate static const (\w+):\w+/g,'const $1');
s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')');
s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)').replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Object|Number|int)=/g,',$1=');
s=s.replace(/receipt\.receipt\.key is String/g,'typeof receipt.receipt.key === "string"');
s=s.replace(/new Dictionary\(true\)/g,'new WeakMap()');
s=s.replace(/\b(owners|rows|seen)\[([^\]]+)\]\s*=(?!=)\s*([^;]+);/g,'$1.set($2,$3);');
s=s.replace(/\b(owners|rows|seen)\[([^\]]+)\]/g,'$1.get($2)');
const api=vm.runInNewContext(s+'\n({arm,clear,bind,consume})');
let n=0;function eq(x,y){n++;assert.strictEqual(x,y)}function throws(f){n++;assert.throws(f)}
function fixture(g,t){const reward={gold:g,tokens:t,boxes:[],items:[]};const claim={displayOnly:true,network:false,reward:{gold:g,tokens:t},receipt:{gold:g,tokens:t,key:'raid-final-v1:fixture'}};return {reward,claim,owner:{},rows:[...(g?[{type:'gold',amount:g}]:[]),...(t?[{type:'tokens',amount:t}]:[])]};}
for(const [g,t] of [[111050,150],[0,9],[700,0]]){
 const f=fixture(g,t);api.arm(f.reward,f.claim);eq(api.bind({...f.reward},f.owner,f.rows),false);eq(api.consume(f.owner,f.rows[0]),false);throws(()=>api.bind(f.reward,f.owner,[]));
 const bad=f.rows.map(x=>({...x}));bad[0].amount++;throws(()=>api.bind(f.reward,f.owner,bad));
 eq(api.bind(f.reward,f.owner,f.rows),true);eq(api.bind(f.reward,f.owner,f.rows),false);
 for(const row of f.rows){eq(api.consume(f.owner,row),true);eq(api.consume(f.owner,row),true);eq(api.consume({},row),false);eq(api.consume(f.owner,{...row}),false);}
}
const a=fixture(100,2),b=fixture(100,2);api.arm(a.reward,a.claim);throws(()=>api.arm(b.reward,b.claim));api.clear(b.reward);eq(api.bind(a.reward,a.owner,a.rows),true);
api.arm(b.reward,b.claim);api.clear(b.reward);eq(api.bind(b.reward,b.owner,b.rows),false);eq(api.consume(b.owner,b.rows[0]),false);
for(const mut of [f=>f.claim.displayOnly=false,f=>f.claim.network=true,f=>f.claim.receipt.key='bad',f=>f.reward.gold++,f=>f.reward.items.push({id:1}),f=>f.reward.xp=1,f=>f.claim.receipt.tokens++]){const f=fixture(100,2);mut(f);throws(()=>api.arm(f.reward,f.claim));}
const c=fixture(5,5);api.arm(c.reward,c.claim);throws(()=>api.bind(c.reward,c.owner,[c.rows[1],c.rows[0]]));eq(api.consume(c.owner,c.rows[0]),false);api.clear(c.reward);
console.log(`PASS ${n} source-translated exact reward/row/owner identity checks, gold+token and single-row, replay suppression, invalid receipt rejection. No payout.`);
