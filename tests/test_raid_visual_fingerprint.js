// The four pins must remain independent of native JSON serialization,
// oversize uint coercion and array property enumeration in keyFor().
const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
const root=path.resolve(__dirname,".."),F=name=>path.join(root,"scripts",name+".as");
function trans(file,cls,names,env={}){
 let s=fs.readFileSync(file,"utf8").replace(new RegExp("package\\s*\\{\\s*public\\s+class\\s+"+cls+"\\s*\\{"),"").replace(/\}\s*\}\s*$/,"");
 s=s.replace(/\b(?:public|private) static const (\w+):\w+/g,"const $1")
 .replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,name,args)=>"function "+name+"("+args.replace(/:(?:\w+|\*)/g,"")+")")
 .replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,"for (var $1 of $2)")
 .replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Object|Array|String|Number|int|uint|Boolean)=/g,",$1=")
 .replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/\b([\w.]+) is String\b/g,'(typeof $1=="string")');
 s=s.replace(/\bint\(/g,"Math.trunc(").replace(/\buint\(/g,"toUint(");
 return vm.runInNewContext(s+"\n({"+names.join(",")+"})",env);
}
const api=trans(F("LocalRaidVisualCandidateDraft"),"LocalRaidVisualCandidateDraft",["keyFor","canonicalBody","canonicalHash"],{
 JSON:{stringify(){throw Error("Host serializer forbidden")}},toUint(){throw Error("Native uint conversion forbidden")}});
const actual=[...fs.readFileSync(F("OfflineRaidVisualCandidates"),"utf8").matchAll(/c=JSON\.parse\(("(?:\\.|[^"\\])*")\);break;/g)].map(x=>JSON.parse(JSON.parse(x[1])));
const pins=["visual-v1:1900001021:c916f584","visual-v1:1900001031:f847709d","visual-v1:1900001051:f8ee49f9","visual-v1:1900001061:29dbec22"];
assert.equal(actual.length,4);
const clone=x=>JSON.parse(JSON.stringify(x));
function refBody(c){
 const m=c.mapLayout.layout;
 return [c.provenance,c.version,c.raidID,c.recordID,c.currentLevel,c.mechsPerPlayer,c.multiplier,c.multiplierEvidence,c.mapLayout.themeID,m.rows,m.columns,m.startLocation,m.layout,...c.rosters.map(r=>[r.type,r.mapCount,...r.members.map(m=>[m.target.hp,m.target.energy,m.target.heat,m.target.resistanceEHP,m.parts.map(p=>[p.slot,p.item,p.color,p.colorEvidence,p.weaponEvidence])])])];
}
function refHash(s){let h=2166136261n;for(let i=0;i<s.length;i++)h=(h*31n+BigInt(s.charCodeAt(i)))&0xffffffffn;return h.toString(16).padStart(8,"0")}
let checks=0;function eq(a,b){assert.equal(a,b);checks++}function diff(a,b){assert.notEqual(a,b);checks++}
for(let i=0;i<actual.length;i++){
 const c=actual[i],body=refBody(c),serialized=JSON.stringify(body);
 eq(api.canonicalBody(body),serialized);eq(api.canonicalHash(serialized),refHash(serialized));eq(api.keyFor(c),pins[i]);eq(c.key,pins[i]);
 // Hidden added properties do not change the pinned semantic array.
 c.rosters.extra="ignored";c.rosters[0].members[0].parts.extra="ignored";
 eq(api.keyFor(c),pins[i]);delete c.rosters.extra;delete c.rosters[0].members[0].parts.extra;
 for(const mutate of [x=>x.rosters[0].members[0].target.hp++,x=>x.rosters[0].members[0].parts[0].color++,x=>x.mapLayout.themeID++,x=>x.rosters.reverse(),x=>x.rosters[0].members[0].parts.reverse()]){
  const altered=clone(c);mutate(altered);diff(api.keyFor(altered),pins[i]);eq(api.keyFor(altered),"visual-v1:"+altered.raidID+":"+refHash(JSON.stringify(refBody(altered))));
 }
}
for(const s of ["","a","xyz","[]","0123456789","ABCDE".repeat(10000)])eq(api.canonicalHash(s),refHash(s));
const m=clone(actual[0]);m.rosters[0].members[0].parts[0].weaponEvidence='"';
assert.throws(()=>api.keyFor(m));checks++;
console.log("PASS "+checks+" pinned fingerprint checks against BigInt reference, serializer and uint disabled");
