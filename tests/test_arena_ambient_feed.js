'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const populationSource=fs.readFileSync(path.join(__dirname,'../scripts/LocalArenaPopulation.as'),'utf8');
const arenaSource=fs.readFileSync(path.join(__dirname,'../scripts/LocalArena.as'),'utf8');
function trans(s){
 return s.replace(/\b(private|public) static (const|var) /g,'var ')
  .replace(/\b(private|public) static function /g,'function ')
  .replace(/\b(\w+):(?:int|uint|Number|Boolean|String|Array|Object|Function|void|\*)(?=[,;)=\s])/g,'$1')
  .replace(/\)\s*:(?:int|uint|Number|Boolean|String|Array|Object|Function|void)\b/g,')')
  .replace(/for each\((var )?(\w+) in ([^)]+)\)/g,(_,v,n,expr)=>'for('+(v||'')+n+' of values('+expr+'))')
  .replace(/([\w.]+) is Array/g,'Array.isArray($1)')
  .replace(/([\w.]+) is String/g,'(typeof $1==="string")')
  .replace(/\bint\(/g,'trunc(')
  .replace(/\buint\(/g,'toUint(')
  .replace(/catch\((\w+):Error\)/g,'catch($1)');
}
const popBody=populationSource.slice(populationSource.indexOf('public class LocalArenaPopulation {')+'public class LocalArenaPopulation {'.length,populationSource.lastIndexOf('}\n}'));
const api=new Function('const trunc=Math.trunc,toUint=x=>x>>>0,values=Object.values,trace=()=>{};'+trans(popBody)+'return {sync,ambientPairs,dailyResults,rememberPair,balancedPair};')();
let checks=0; const equal=(a,b)=>{assert.equal(a,b);checks++},ok=a=>{assert.ok(a);checks++};
const copy=o=>JSON.parse(JSON.stringify(o)),DAY=86400000,HOUR=3600000,counts=[14,24,39,59,84,104,119,134,149,164,179,194,219,244,284,214,224,234,254,274,294,314,334,344,346];
function rowFor(dm,seed,rank){return{seed,progress:dm.getLadderProgressBaseByRank(rank)+2,wins:0,losses:0,streak:0,level:1};}
function valid(r){return r&&Number.isInteger(r.seed)&&r.seed>=0&&r.seed<5000&&Number.isInteger(r.progress)&&r.progress>=1&&r.progress<=125;}
function progressFor(p,streak,won){return Math.max(1,Math.min(125,p+(won?1:-1)))}
function levelFor(r){return Math.min(250,r.progress+1)}
function keyFor(seed){return 'r'+seed}
const s={pending:0,topFormat:1,sequence:3,progress:66,wins:2,losses:1,history:[{opponent:'BOT: actual',result:'win',replay:{actions:[1]}}],rivals:{version:2,rows:{}}};
let flushCount=0,fail=false;
const dm={getLadderProgressBaseByRank:r=>(25-r)*5+1,getLadderRankByProgress:p=>25-Math.floor((p-1)/5),myProfile:{gold:100,tokens:20},player1PlayerID:1,LOCAL_PLAYER_ID:1,gameType:1,guestSharedObject:{data:{mechLocalArena:s},flush(){flushCount++;if(fail){fail=false;throw Error('denied')}return 'flushed'}}};
for(let i=0;i<158;i++)s.rivals.rows[keyFor(i)]=rowFor(dm,i,1+i%25);
const sync=t=>api.sync(s,dm,t,158,counts,keyFor,rowFor,valid,progressFor,levelFor);
const guestBefore=JSON.stringify({history:s.history,progress:s.progress,wins:s.wins,losses:s.losses,profile:dm.myProfile});
equal(sync(100*DAY),true);equal(flushCount,1);equal(Object.keys(s.rivals.rows).length,2500);equal(s.population.feed.length,0);equal(api.ambientPairs(s,100*DAY).length,0);
for(const row of Object.values(s.rivals.rows)){equal(row.wins,0);equal(row.losses,0);ok(!row.simulatedRankedWins&&!row.simulatedRankedLosses)}
const prev=copy(s.rivals.rows),tod=101*DAY;equal(sync(tod),true);equal(flushCount,2);equal(s.population.feed.length,10);
for(const pair of s.population.feed){
 equal(pair.day,101);ok(pair.winner!==pair.loser);
 equal(s.rivals.rows[pair.winner].seed,pair.winnerSeed);equal(s.rivals.rows[pair.loser].seed,pair.loserSeed);
 equal(s.rivals.rows[pair.winner].simulatedRankedWins-(prev[pair.winner]?.simulatedRankedWins||0),1);
 equal(s.rivals.rows[pair.loser].simulatedRankedLosses-(prev[pair.loser]?.simulatedRankedLosses||0),1);
 equal(s.rivals.rows[pair.winner].wins-prev[pair.winner].wins,1);equal(s.rivals.rows[pair.loser].losses-prev[pair.loser].losses,1);
}
let persisted=JSON.stringify(s),prior=s.population,oldRows=s.rivals.rows;
for(let hour=0;hour<24;hour++){const result=api.ambientPairs(s,tod+hour*HOUR);equal(result.length,2);ok(result[0].winner!==result[1].winner);for(const row of result)ok(s.population.feed.some(a=>a.winner===row.winner&&a.loser===row.loser));equal(JSON.stringify(s),persisted);}
ok(JSON.stringify(api.ambientPairs(s,tod))!==JSON.stringify(api.ambientPairs(s,tod+HOUR)));
equal(sync(tod+HOUR),false);equal(flushCount,2);
fail=true;let caught=false;try{sync(102*DAY)}catch(e){caught=true}ok(caught);equal(s.population,prior);equal(s.rivals.rows,oldRows);equal(JSON.stringify(s),persisted);equal(flushCount,4);
equal(api.ambientPairs(s,102*DAY).length,0);equal(api.ambientPairs({...s,population:{version:1,day:101,joined:0}},tod).length,0);
const malformed=copy(s);malformed.population.feed=[{...s.population.feed[0],winnerSeed:4999},{...s.population.feed[0],day:100},{...s.population.feed[0],loser:"missing"}];equal(api.ambientPairs(malformed,tod).length,0);
const repeat=copy(s);repeat.population.feed=Array(10).fill(s.population.feed[0]);equal(api.ambientPairs(repeat,tod).length,1);repeat.population.feed.push(s.population.feed[0]);equal(api.ambientPairs(repeat,tod).length,0);
equal(JSON.stringify({history:s.history,progress:s.progress,wins:s.wins,losses:s.losses,profile:dm.myProfile}),guestBefore);
// Optional journal changes neither rank settlement nor counters (same exact routine).
for(let i=0;i<10;i++){let a=copy(prev),b=copy(prev),sample=[];equal(api.dailyResults(a,dm,200+i,1,valid,progressFor,levelFor,null),api.dailyResults(b,dm,200+i,1,valid,progressFor,levelFor,sample));equal(JSON.stringify(a),JSON.stringify(b));equal(sample.length,10);}
let rows={a:{seed:0,progress:1,wins:0,losses:0,streak:0,level:1},b:{seed:1,progress:1,wins:0,losses:0,streak:0,level:1}};
let sample=[];equal(api.dailyResults(rows,dm,101,1,valid,progressFor,levelFor,sample),0);equal(sample.length,0);
// Exercise exact wall source with mocked native rendering; no Android claim.
const source=arenaSource.slice(arenaSource.indexOf('    private static function escapeHTML'),arenaSource.indexOf('    public static var status:String'));
const wall=new Function('LocalArenaPopulation','LocalArenaLeague','LocalArenaMatch','stockText','Date','const values=Object.values;'+trans(source)+'return winningWall;')({ambientPairs:api.ambientPairs},{displayNick:x=>x.slice(5)},{active:false},()=>'%PLAYER1% beat %PLAYER2%',function(){this.time=tod;});
let outputs=[],screen={txtWinningWall:{text:'old'},addWinningWallMessage(x){outputs.push(x)},createWinningWallMobileBitmap(){}},mockDM={myProfile:{playerName:'Guest<safe>'},replaceStringInText:(x,k,v)=>x.replace(k,v),runAsMobile:true};
const state=copy(s);state.history=Array.from({length:8},(_,i)=>({id:i+1,opponent:'BOT: guest-rival-'+i,result:i===6?'cancel':i%2?'loss':'win'}));
const wallBefore=JSON.stringify(state);wall(screen,mockDM,state,true);equal(outputs.length,1);let html=outputs[0];equal((html.match(/<BR>/g)||[]).length,5);equal((html.match(/Local league \(simulated\)/g)||[]).length,1);ok(html.includes('Guest&lt;safe&gt;'));ok(html.includes('guest-rival-7'));ok(html.includes('guest-rival-5'));ok(html.includes('guest-rival-4'));ok(!html.includes('guest-rival-6'));equal(JSON.stringify(state),wallBefore);
wall(screen,mockDM,state,false);equal(outputs.length,1);
delete state.population.feed;wall(screen,mockDM,state,true);html=outputs[1];equal((html.match(/<BR>/g)||[]).length,5);ok(!html.includes('Local league'));ok(html.includes('guest-rival-2'));equal(outputs.length,2);
state.pending=1;wall(screen,mockDM,state,true);equal(outputs.length,2);
console.log('PASS '+checks+' ambient feed transaction, bounded selection, old saves, exact wall source and no mutation checks');
