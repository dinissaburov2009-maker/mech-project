'use strict';
/* Execute exact display-identity source, mechanically converted from AS3. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const league=fs.readFileSync(path.join(__dirname,'../scripts/LocalArenaLeague.as'),'utf8');
const replay=fs.readFileSync(path.join(__dirname,'../scripts/LocalArenaReplay.as'),'utf8');
const arena=fs.readFileSync(path.join(__dirname,'../scripts/LocalArena.as'),'utf8');
const matchSource=fs.readFileSync(path.join(__dirname,'../scripts/LocalArenaMatch.as'),'utf8');
function arr(name){const raw=league.match(new RegExp(name+':Array=(\\[[^;]+\\]);'));assert.ok(raw,name);return raw[1];}
function number(name){const raw=league.match(new RegExp(name+':int=(\\d+);'));assert.ok(raw,name);return raw[1];}
function method(name) {
  const pattern=new RegExp('    (?:private|public) static function '+name+'\\(([^)]*)\\):[A-Za-z]+ \\{([\\s\\S]*?)\\n    \\}');
  const m=league.match(pattern);assert.ok(m,name);
  return 'function '+name+'('+m[1].replace(/:[A-Za-z*]+/g,'')+'){'+m[2].replace(/(\w+):(?:int|String|Array|Boolean|Number)\b/g,'$1').replace(/opponent is String/g,'typeof opponent==="string"').replace(/int\(/g,'trunc(')+'}';
}
const list=league.match(/DISPLAY_NICKS:Array=\(([\s\S]*?)\)\.split\("\|"\);/);assert.ok(list);
const scope='const NAMES='+arr('NAMES')+',HANDLE_A='+arr('HANDLE_A')+',HANDLE_B='+arr('HANDLE_B')+';const FIRST_VIRTUAL='+number('FIRST_VIRTUAL')+',VIRTUAL_COUNT='+number('VIRTUAL_COUNT')+';const trunc=Math.trunc,DISPLAY_NICKS=('+list[1]+').split("|");';
const {NAMES,DISPLAY_NICKS,displayNick,replayNick,virtualKey,virtualSeed,newKey,canonicalSeed}=new Function(scope+['virtualKey','virtualSeed','newKey','canonicalSeed','displayNick','replayNick'].map(method).join('\n')+'return {NAMES,DISPLAY_NICKS,displayNick,replayNick,virtualKey,virtualSeed,newKey,canonicalSeed};')();
let checks=0;function equal(a,b){assert.equal(a,b);checks++}function ok(a){assert.ok(a);checks++}
equal(DISPLAY_NICKS.length,5000);const keys=[],aliases=new Set();
for(let seed=0;seed<5000;seed++){
  const key=seed<8?NAMES[seed]:seed<158?newKey(seed-7):virtualKey(seed);keys.push(key);
  equal(canonicalSeed(key),seed);
  if(seed>=158)equal(virtualSeed(key),seed);
  const alias=displayNick('BOT: '+key);
  equal(alias,DISPLAY_NICKS[seed]);
  equal(displayNick('BOT: '+key),alias);
  equal(displayNick(alias),alias);
  equal(replayNick('BOT: '+key,key),alias);
  equal(replayNick(undefined,key),alias);
  equal(replayNick('BOT: '+key,'stale label'),alias);
  equal(replayNick(undefined,alias),alias);
  ok(/^[A-Za-z0-9._-]{3,18}$/.test(alias));
  ok(!aliases.has(alias.toLowerCase()));aliases.add(alias.toLowerCase());
}
equal(aliases.size,5000);
for(const key of keys)ok(!aliases.has(key.toLowerCase()));
for(let i=0;i<8;i++){equal(displayNick('BOT: '+NAMES[i]+' 42'),DISPLAY_NICKS[i]);equal(replayNick(undefined,NAMES[i]+' 42'),DISPLAY_NICKS[i]);}
equal(canonicalSeed('Raven-A004'),-1);equal(canonicalSeed('Echo-A004'),11);equal(displayNick('BOT: Raven-A001'),DISPLAY_NICKS[8]);
equal(displayNick('BOT: stranger'),'stranger');equal(displayNick('GHOST: Raven'), 'GHOST: Raven');equal(displayNick('Echo-A004'),'Echo-A004');
equal(replayNick('GHOST: Raven','Echo-A004'),'Echo-A004');equal(replayNick('BOT: unknown','Unknown name'),'Unknown name');
const oldHistory={id:1,opponent:'BOT: Echo-A004',result:'loss',replay:{name1:'Actual guest',name2:'Echo-A004',actions:[{name:'fire'}]}};
const before=JSON.stringify(oldHistory);equal(replayNick(oldHistory.opponent,oldHistory.replay.name2),DISPLAY_NICKS[11]);equal(JSON.stringify(oldHistory),before);
ok(replay.includes('o.playerName1=r.name1;o.playerName2=LocalArenaLeague.replayNick(h.opponent,r.name2)'));
ok(arena.includes('LocalArenaLeague.displayNick(String(h.opponent))'));
ok(matchSource.includes('ranked?LocalArenaLeague.displayNick(botName):botName'));
ok(matchSource.includes('state.history[state.history.length-1].opponent=botName'));
ok(league.includes('pool.push({nick:"BOT: "+key,progress:uint(row.progress),seed:uint(row.seed),level:uint(row.level)})'));
ok(league.includes('item.playerName=row.local?row.nick:displayNick(row.nick)'));
ok(league.includes('LocalArenaPopulation.sync(s,dm,now,FIRST_VIRTUAL,VIRTUAL_COUNTS,virtualKey,virtualRow,validRow,LocalArena.progressAfter,levelFor)'));
console.log('PASS '+checks+' identity/alias/replay/source checks (all 5000 canonical seeds; old persisted history stays byte-identical).');
