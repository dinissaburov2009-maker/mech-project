const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
const root=path.resolve(__dirname,".."),match=fs.readFileSync(path.join(root,"scripts/LocalArenaMatch.as"),"utf8"),league=fs.readFileSync(path.join(root,"scripts/LocalArenaLeague.as"),"utf8");
function method(name,source){
 const start=source.indexOf("function "+name+"(");assert(start>=0);
 const brace=source.indexOf("{",start);let level=1,i=brace+1;
 for(;i<source.length&&level;i++){if(source[i]==="{")level++;if(source[i]==="}")level--}
 assert.equal(level,0);
 return source.slice(start,i)
 .replace(/function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')')
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for (var $1 of $2)')
 .replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Object|Number|int|Boolean|Array|String)=/g,',$1=')
 .replace('for (var row of s.rivals.rows)','for (var row of Object.values(s.rivals.rows))').replace(/catch\((\w+):Error\)/g,'catch($1)').replace(/\bint\(/g,'Math.trunc(').replace(/\buint\(/g,'toUint(');
}
let n=0;function eq(a,b){n++;assert.equal(JSON.stringify(a),JSON.stringify(b))}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
const toUint=x=>x>>>0,dm={itemsDB:{},getLadderRankByProgress:p=>Math.ceil(p/5),myPlayerData:{getMechPowerRating:()=>20}};
function build(k,variant=0){const rows=[[k*10+1+variant,"torso",0,0],[k*10+3,"leg",0,0],[k*10+5,"sideWeapon",1,0]];
 for(const [id,type] of rows)dm.itemsDB[id]={itemID:id,chainID:k*100+({torso:1,leg:2,sideWeapon:3}[type])};return rows}
const leagueState={progress:70,rivals:{rows:{}}};
for(let i=0;i<80;i++)leagueState.rivals.rows["r"+i]={progress:i<55?70:60,seed:i,level:100};
leagueState.rivals.rows.duplicate={progress:70,seed:1,level:100};
const before=JSON.stringify(leagueState);
const leagueAPI=vm.runInNewContext(method("previewRows",league)+"\n({previewRows})",{toUint,validProgress:v=>Number.isInteger(v)&&v>0,validRow:r=>r&&Number.isInteger(r.seed),levelFor:()=>1,LocalArenaPopulation:{ready:s=>s%2===0}});
for(let i=0;i<100;i++){
 const rows=leagueAPI.previewRows(leagueState,dm,2,123);
 eq(rows.length,24);ok(rows.every(r=>r.seed!==2&&r.seed<55&&r.progress===70));
 eq(new Set(rows.map(r=>r.seed)).size,24);eq(JSON.stringify(leagueState),before);
}
const chosen=[build(1),build(2),build(3)],candidate=[build(1,1),build(2),build(4),build(5),build(6),build(7),build(8),build(9)];
let calls=0,fallback=0;
const bots={status:"actual",choose(_d,_slot,seed){calls++;this.status="cosmetic "+seed;return candidate[(seed-1)%candidate.length]}};
function native(k){const b=build(k);return {torso:b[0][0],leg:b[1][0],sideWeapon1:b[2][0]}}
dm.createSpecificMechStructure_ItemBased=()=>{fallback++;return native(9)};
const env={toUint,teamParts:chosen,teamCount:3,searchPreviews:null,previewIndex:0,state:leagueState,opponentSeed:99,
 LocalArenaLeague:{previewRows:()=>candidate.map((_,i)=>({seed:i+1,progress:70,level:100}))},LocalArenaBots:bots,
 raidPractice:false,phase:"search",itemStructure:b=>JSON.parse(JSON.stringify(b))};
const api=vm.runInNewContext(["shadowKey","addShadow","prepareSearchPreviews","vsPreview"].map(x=>method(x,match)).join("\n")+"\n({shadowKey,prepareSearchPreviews,vsPreview})",env);
const actual=JSON.stringify(chosen);api.prepareSearchPreviews(dm);ok(env.searchPreviews.length>=4&&env.searchPreviews.length<=6);
eq(bots.status,"actual");eq(JSON.stringify(chosen),actual);eq(fallback,0);ok(calls<=24);
const forbidden=new Set(chosen.map(x=>api.shadowKey(dm,x))),keys=new Set(env.searchPreviews.map(x=>api.shadowKey(dm,x)));
ok([...keys].every(x=>!forbidden.has(x)));eq(keys.size,env.searchPreviews.length);
for(const phase of ["search","starting","pick","battle"]){
 env.phase=phase;const cycle=[];
 for(let i=0;i<env.searchPreviews.length*3;i++){const shadow=api.vsPreview(dm,1,2);ok(!forbidden.has(api.shadowKey(dm,shadow)));cycle.push(api.shadowKey(dm,shadow))}
 eq(cycle.slice(0,env.searchPreviews.length),cycle.slice(env.searchPreviews.length,env.searchPreviews.length*2));
}
eq(JSON.stringify(chosen),actual);eq(JSON.stringify(leagueState),before);
env.LocalArenaLeague.previewRows=()=>[];env.phase="search";dm.createSpecificMechStructure_ItemBased=()=>{fallback++;return native(fallback===1?1:fallback===2?10:11)};
fallback=0;api.prepareSearchPreviews(dm);eq(env.searchPreviews.length,2);ok(env.searchPreviews.every(x=>!forbidden.has(api.shadowKey(dm,x))));
dm.createSpecificMechStructure_ItemBased=()=>native(1);bad(()=>api.prepareSearchPreviews(dm));eq(env.searchPreviews.length,0);
ok(match.includes("if(!raidPractice)prepareSearchPreviews(dm);\n            id=LocalArena.reserve(state)"));
eq((match.match(/searchPreviews=null;previewIndex=0;/g)||[]).length,3);
ok(match.includes("sm.screenVS.startPickMechFlow(previews)")&&match.includes("sm.screenVS.battleStarted(dm.playersData[dm.LOCAL_OPPONENT_ID].mechStructures[1])"));
ok(league.includes('field.text="ONLINE: "+pop.ready;')&&!league.includes('/ READY: '));
console.log("PASS "+n+" focused actual AS source-translation assertions; no Android.");
