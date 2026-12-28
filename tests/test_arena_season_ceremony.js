// Exercise the actual pure AS methods via the repository's existing
// lightweight source-translation pattern. No AVM2 or Android claim.
const fs=require('fs'), assert=require('assert'),vm=require('vm'),path=require('path'),cp=require('child_process');
const root=path.resolve(__dirname,'..');
function trans(file,cls,names,env={}){
 let s=fs.readFileSync(file,'utf8').replace(new RegExp('package\\s*\\{[\\s\\S]*?public\\s+class\\s+'+cls+'\\s*\\{'),'').replace(/\}\s*\}\s*$/,'');
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,'const $1')
 .replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)')
 .replace(/for each\((\w+) in ([^)]+)\)/g,'for ($1 of $2)')
 .replace(/catch\((\w+):Error\)/g,'catch($1)')
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Number|int|Boolean|Array|Object|\*)=/g,',$1=')
 .replace(/\b([\w.]+(?:\[\w+\])?) is Array\b/g,'Array.isArray($1)').replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")')
 .replace(/\b([\w.]+) is Boolean\b/g,'(typeof $1=="boolean")').replace(/\bint\(/g,'Math.trunc(');
 return vm.runInNewContext(s+'\n({'+names.join(',')+'})',env);
}
const api=trans(path.join(root,'scripts','LocalArenaSeasonCeremonyDraft.as'),'LocalArenaSeasonCeremonyDraft',['choose','same','completionRow','markSeen']);
const capturePath=process.argv[2]||path.join(root,'reports','capture.zip');
const observed=JSON.parse(cp.execFileSync('python3',['-c',[
'import json,zipfile,sys',
'with zipfile.ZipFile(sys.argv[1]) as z: o=json.loads(z.read("original_capture_clean.json"))',
'def find(o,key):',
' if isinstance(o,dict):',
'  if key in o: yield o[key]',
'  for x in o.values(): yield from find(x,key)',
' elif isinstance(o,list):',
'  for x in o: yield from find(x,key)',
'print(json.dumps({"ranks":next(find(o,"rankPerLadderProgressList")),"prizes":next(find(o,"seasonEndRewardsData"))}))'
].join('\n'),capturePath]).toString());
const ranks=observed.ranks,prizes=observed.prizes;
const copy=x=>JSON.parse(JSON.stringify(x));
let count=0;function eq(a,b){count++;assert.strictEqual(JSON.stringify(a),JSON.stringify(b))}function ok(a){count++;assert.ok(a)}
const W=604800000,S=172800000,start=S+100*W;
function expected(rank){
 let box=0;
 for(const p of prizes)if(rank<=p.ladderLevelRequired)box=p.rewardGachaMachineIDs[0];
 return box;
}
function fixture(high=50,closing=43,week=start,box=expected(ranks[high])){
 const row={start:week,deadline:week+W,highestProgress:high,closingProgress:closing,played:true,rewardBox:box};
 const r={start:week,box,cards:[123,456,789],credited:true};
 const s={version:1,progress:closing,season:{version:1,start:week+W,deadline:week+2*W,closed:[row],rewards:[r]}};
 return {s,p:[box],row,r,now:week+W};
}
// Every possible achieved/closing combination against the exact captured
// native rank table and nine authored prize tiers. All choices read-only.
for(let high=1;high<=125;high++)for(let close=1;close<=high;close++){
 const {s,p,row,r,now}=fixture(high,close),before=JSON.stringify(s),pb=JSON.stringify(p);
 const result=api.choose(s,p,ranks,now);
 ok(result);eq(result.highest,high);eq(result.closing,close);
 eq(result.rank,ranks[high]);eq(result.closingRank,ranks[close]);eq(result.box,expected(ranks[high]));
 eq(result.cards,r.cards);ok(result.cards!==r.cards);eq(JSON.stringify(s),before);eq(JSON.stringify(p),pb);
 ok(api.completionRow(s,p,ranks,now,result)===row);
}
let f=fixture(),pick=()=>api.choose(f.s,f.p,ranks,f.now);
let show=pick();ok(show);f.p=f.p.map(String);ok(api.same(show,pick())); // old native packages parse strings
f.s.progress=125;ok(api.same(show,pick())); // current rank can change; archived rank immutable
eq(api.completionRow(f.s,f.p,ranks,f.now,{...show,cards:[123,456,112]}),null);
let before=JSON.stringify(f.s),oldRow=api.completionRow(f.s,f.p,ranks,f.now,show);
ok(oldRow===f.row);
let flushed=0;eq(api.markSeen(oldRow,()=>{flushed++;eq(oldRow.ceremonySeen,true);return "pending"}),false);
eq(JSON.stringify(f.s),before);eq(flushed,1);ok(api.same(pick(),show));
eq(api.markSeen(oldRow,()=>{throw new Error('IO failure')}),false);eq(JSON.stringify(f.s),before);
eq(api.markSeen(oldRow,()=>"flushed"),true);eq(oldRow.ceremonySeen,true);
eq(pick(),null);eq(api.choose(copy(f.s),copy(f.p),ranks,f.now),null);
eq(f.s.season.rewards,[f.r]);eq(f.p,[String(f.row.rewardBox)]);eq(f.s.progress,125);
eq(api.markSeen(oldRow,()=>{throw new Error('duplicate flush')}),false);
f=fixture();f.row.ceremonySeen=false;before=JSON.stringify(f.s);
eq(api.markSeen(f.row,()=>"pending"),false);eq(JSON.stringify(f.s),before);
eq(api.markSeen(f.row,()=>"flushed"),true);eq(pick(),null);
// One-time session suppression is presentation-only.
f=fixture();show=pick();before=JSON.stringify(f.s);eq(api.choose(f.s,f.p,ranks,f.now,{[show.key]:true}),null);eq(JSON.stringify(f.s),before);
// Stale/incomplete/malformed/missing archive rows or actual saved rewards
// must not generate a ceremony, mutate state or mark an unknown row as seen.
const invalid=[
 x=>delete x.row.closingProgress,x=>delete x.row.played,x=>delete x.row.rewardBox,
 x=>delete x.row.highestProgress,x=>x.row.played=false,x=>x.row.ceremonySeen='yes',
 x=>x.row.highestProgress=0,x=>x.row.highestProgress=126,x=>x.row.highestProgress='50',
 x=>x.row.closingProgress=51,x=>x.row.start+=1,x=>x.row.deadline+=1,
 x=>x.row.rewardBox=x.row.rewardBox===500?501:500,x=>x.now-=1,
 x=>x.s.season.closed.push(copy(x.row)),x=>x.s.season.rewards.push(copy(x.r)),
 x=>x.s.season.rewards=[],x=>x.r.credited=false,x=>x.r.box=500,x=>x.r.start+=W,
 x=>x.r.cards=[],x=>x.r.cards=[1,2],x=>x.r.cards=[1,2,3,4,5],x=>x.r.cards=[1,2,'3'],
 x=>x.r.cards=[1,-1,3],x=>x.r.cards=[1,2,1.1],
 x=>x.p=[],x=>x.p.push(x.p[0]),x=>x.p=[String(x.p[0]).padStart(4,'0')],
 x=>x.s.version=2,x=>x.s.progress=0,x=>x.s.season.start+=1,
 x=>x.s.season.deadline+=1,x=>x.s.season.closed=Array(13).fill(copy(x.row)),
 x=>x.s.season.closed=[],x=>x.s.season.closed=null,x=>x.s.season.rewards=null,
];
for(const change of invalid){
 f=fixture();show=pick();change(f);before=JSON.stringify(f.s);const pb=JSON.stringify(f.p);
 eq(pick(),null);eq(api.completionRow(f.s,f.p,ranks,f.now,show),null);eq(JSON.stringify(f.s),before);eq(JSON.stringify(f.p),pb);
}
f=fixture();eq(api.choose(f.s,f.p,[],f.now),null);eq(api.choose(f.s,f.p,ranks,NaN),null);
// Two saved weeks with same prize ID, both exact package records. Show
// newest unseen only; mark newest and then older, no prize consumption.
f=fixture();const o=fixture(50,43,start-W);
f.s.season.closed.unshift(o.row);f.s.season.rewards.unshift(o.r);f.p.unshift(o.p[0]);
show=pick();eq(show.start,start);ok(api.completionRow(f.s,f.p,ranks,f.now,show)===f.row);
eq(api.markSeen(f.row,()=>"flushed"),true);eq(pick().start,start-W);
eq(api.markSeen(o.row,()=>"flushed"),true);eq(pick(),null);eq(f.p.length,2);eq(f.s.season.rewards.length,2);
// Missing or extra archived rows cannot steal a differently earned box.
f=fixture();const st=fixture(125,125,start-W);
f.s.season.closed.unshift(st.row);f.s.season.rewards.unshift(st.r);f.p.unshift(st.p[0]);
eq(pick().start,start);f.p.pop();eq(pick().start,start-W);eq(f.s.season.rewards.length,2);
console.log('PASS '+count+' translated source assertions: all 7,875 highest/closing pairs; exact original box mapping, duplicate/stale/clock guards, package count, cold seen and marker flush failure. No economy write, Android, native claim or rank reset.');
