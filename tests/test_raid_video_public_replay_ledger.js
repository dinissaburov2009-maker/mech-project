// Real video observations as a fixture for the existing source-only ledger.
// This validates best replacement, not the hidden original score function.
const fs=require('fs'),assert=require('assert'),vm=require('vm'),path=require('path');
let s=fs.readFileSync(path.resolve(__dirname,'../scripts/LocalRaidProgress.as'),'utf8');
s=s.replace(/package\s*\{\s*public\s+class\s+LocalRaidProgress\s*\{/, '').replace(/\}\s*\}\s*$/,'');
s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,'const $1');
s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>'function '+name+'('+args.replace(/:(?:\w+|\*)/g,'')+')');
s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)');
s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object)=/g,',$1=').replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")').replace(/\bint\(/g,'Math.trunc(');
const p=vm.runInNewContext(s+'\n({fresh,valid,total,observe,reserve,finish})');
const x=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../data/raid_public_replay_leaderboard_observations.json'),'utf8'));
let n=0;function eq(a,b){n++;assert.strictEqual(a,b)}function ok(a){n++;assert.ok(a)}
let l=p.fresh(0,0);
const unknownEarlier=x.start.total-x.start.best_score; // video proves aggregate only
const syntheticPartition=[1300,2600,3900,unknownEarlier-7800]; // arbitrary illustrative split, NOT original four scores
function win(score){let t=p.reserve(l,'observed-map-'+l.tier);ok(t);let r=p.finish(l,t,true,score,true);ok(r);eq(p.finish(l,t,true,score,true),null);ok(p.valid(l));return r;}
for(let i=0;i<4;i++){eq(l.tier,i);let r=win(syntheticPartition[i]);ok(r.firstClear&&r.newBest);p.observe(l,0,i+1)}
eq(p.total(l),unknownEarlier);eq(l.tier,4);let r=win(x.start.best_score);eq(r.best,x.start.best_score);eq(r.total,x.start.total);ok(r.firstClear&&r.newBest);
let best=x.start.best_score, total=x.start.total;
for(const a of x.attempts){r=win(a.score);eq(r.firstClear,false);eq(r.newBest,a.score>best);eq(r.best,a.best_after);eq(r.total,a.total_after);eq(a.total_after-total,Math.max(0,a.score-best));eq(a.gold_delta,0);eq(a.token_delta,0);best=a.best_after;total=a.total_after;}
eq(p.total(l),17186);p.observe(l,0,5);eq(l.tier,5);eq(p.total(l),17186);p.observe(l,0,6);eq(p.reserve(l,'no-more'),null);p.observe(l,1,0);eq(l.archive[0].total,17186);eq(p.total(l),0);ok(p.valid(l));
const prizes=new Map();for(const snap of x.prize_preview_rows)for(const [rank,g,t] of snap.rows){const key=JSON.stringify([g,t]);if(prizes.has(rank))eq(prizes.get(rank),key);else prizes.set(rank,key);}
// Do not interpolate holes or turn prize previews into grants.
for(let a of x.attempts)eq(prizes.get(a.rank_after),JSON.stringify([a.prize_preview_gold,a.prize_preview_tokens]));
console.log('PASS observed three replay scores, exact original total deltas, no repeat first-clear flag, duplicate callback rejected and archive retained; '+prizes.size+' distinct observed rank-prize rows; '+n+' checks. No official scoring formula or settlement implemented.');
