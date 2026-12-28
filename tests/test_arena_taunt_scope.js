const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
const source=fs.readFileSync(path.resolve(__dirname,"../scripts/fix_admin_ui.py"),"utf8");
const at=source.indexOf("    private static function localArenaTauntScope("),end=source.indexOf("    public static function localArenaVisualReward",at);
assert(at>0&&end>at);
const as=source.slice(at,end).replace(/\b(?:private|public) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>"function "+n+"("+a.replace(/:\w+/g,"")+")").replace(/\bvar (\w+):\w+/g,"var $1");
let n=0;function eq(a,b){n++;assert.strictEqual(a,b)}function ok(a){n++;assert.ok(a)}function bad(fn){n++;assert.throws(fn)}
const battle={},other={},dm={},sm={screenBattle:battle},arena={battleRunning:true,fullCombat:()=>true};
const game={getInstance:()=>dm},screens={getInstance:()=>sm};
const api=vm.runInNewContext(as+"\n({localArenaTauntView,localArenaTauntAnimations})",{PKG:"",LocalArenaMatch:arena,getDefinitionByName:n=>n==="BMDataManager"?game:screens});
for(let size=1;size<=3;size++){
 for(let choice=1;choice<=size;choice++){
  const anim=[],view={parent:{},torso:{},getActiveAnimations:()=>anim},row={mechView:view};
  eq(api.localArenaTauntView(battle,row),view);eq(api.localArenaTauntAnimations(battle,view),anim);eq(anim.length,0);
  // Same native logical selected row is missing during switching; authored
  // bubble remains outside this helper, only native animation predicate is false.
  eq(api.localArenaTauntView(battle,null),null);eq(api.localArenaTauntView(battle,{}),null);
  eq(api.localArenaTauntView(battle,{mechView:null}),null);
  ok(api.localArenaTauntAnimations(battle,null).length>0);
  view.parent=null;eq(api.localArenaTauntView(battle,row),null);ok(api.localArenaTauntAnimations(battle,view).length>0);
  view.parent={};view.torso=null;eq(api.localArenaTauntView(battle,row),null);ok(api.localArenaTauntAnimations(battle,view).length>0);
  view.torso={};anim.push("nativeAttack");eq(api.localArenaTauntView(battle,row),view);eq(api.localArenaTauntAnimations(battle,view),anim);eq(anim.length,1);
  view.getActiveAnimations=()=>null;ok(api.localArenaTauntAnimations(battle,view).length>0);
  view.getActiveAnimations=()=>{throw Error("unrelated genuine error")};bad(()=>api.localArenaTauntAnimations(battle,view));
 }
}
for(const outside of [
 ()=>{arena.battleRunning=false;return battle},
 ()=>{arena.fullCombat=()=>false;return battle},
 ()=>other
]){
 arena.battleRunning=true;arena.fullCombat=()=>true;
 const b=outside(),view={getActiveAnimations:()=>null};
 eq(api.localArenaTauntView(b,{mechView:view}),view);eq(api.localArenaTauntAnimations(b,view),null);
 bad(()=>api.localArenaTauntView(b,null));bad(()=>api.localArenaTauntAnimations(b,null));
}
ok(source.includes("code=taunt_access(code,bytes.fromhex('2a630766ad44'),'localArenaTauntView',7,1,True)"));
ok(source.includes("code=taunt_access(code,bytes.fromhex('620846bf3400'),'localArenaTauntAnimations',8,1)"));
ok(source.includes("code=taunt_access(code,bytes.fromhex('2a630466ad44'),'localArenaTauntView',4,2,True)"));
console.log("PASS "+n+" scoped active/unavailable/switching/outside mode, 1v1/2v2/3v3 native-view source assertions. No Android.");
