// Exact source-translated local badge transaction, never a native fight assertion.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
let src=fs.readFileSync(path.resolve(__dirname,'../scripts/LocalArenaReplayWatched.as'),'utf8');
src=src.replace(/package\s*\{\s*public\s+class\s+LocalArenaReplayWatched\s*\{/,'').replace(/\}\s*\}\s*$/,'')
  .replace(/public static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:\w+/g,'')+')')
  .replace(/for each\(var (\w+):\w+ in ([^)]+)\)/g,'for(var $1 of $2)')
  .replace(/var (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:\w+|\*)=/g,',$1=')
  .replace(/row.id is Number/g,'typeof row.id==="number"').replace(/store.data.mechLocalArena.history is Array/g,'Array.isArray(store.data.mechLocalArena.history)').replace(/catch\((\w+):Error\)/g,'catch($1)');
const api=vm.runInNewContext(src+'\n({mark,isWatched})');
let n=0;const eq=(a,b)=>{n++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))};
const fixture=()=>{const row={id:1,replay:{actions:[1],score:2},result:'win',progress:77};const other={id:2,replay:{actions:[2]},result:'loss'};let calls=0;
const data={profile:{gold:3,tokens:2},items:[{id:2}],mechLocalArena:{history:[row,other],pending:0,progress:77}};return{row,other,store:{data,flush(){calls++;return 'flushed'}},calls:()=>calls};};
let f=fixture(),before=JSON.stringify(f.store.data);eq(api.isWatched(f.row),false);eq(api.mark(f.store,f.row,f.row.replay),true);eq(f.calls(),1);eq(api.isWatched(f.row),true);eq(api.isWatched(f.other),false);
eq(api.mark(f.store,f.row,f.row.replay),true);eq(f.calls(),1);eq(JSON.stringify(f.store.data).replace(',"replayWatched":true',''),before);eq(api.isWatched(JSON.parse(JSON.stringify(f.row))),true);
for(const mutate of [f=>f.store.data.mechLocalArena.pending=1,f=>f.store.data.mechLocalArena.history.reverse().push({...f.row}),f=>f.store.data.mechLocalArena.history.shift(),f=>f.row.id="1"]){f=fixture();mutate(f);before=JSON.stringify(f.store.data);eq(api.mark(f.store,f.row,f.row.replay),false);eq(f.calls(),0);eq(JSON.stringify(f.store.data),before);}
for (const mode of ['pending','throw']){f=fixture();before=JSON.stringify(f.store.data);f.store.flush=()=>{if(mode==='throw')throw Error('disk');return 'pending'};eq(api.mark(f.store,f.row,f.row.replay),false);eq(JSON.stringify(f.store.data),before);}
f=fixture();eq(api.mark(f.store,{...f.row},f.row.replay),false);eq(api.mark(f.store,f.row,{...f.row.replay}),false);eq(f.calls(),0);
console.log('PASS',n,'watched badge assertions; exact replay identity, idempotent, cold round trip, rollback and guest unchanged');
