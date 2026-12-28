"""Mechanically translate exact AS3 admin setter / existing level and box reducers.
Synthetic mocks only; the native popup and actual AIR save require Android QA."""
import json,re,subprocess,tempfile,zipfile,sys
from pathlib import Path
src=Path('scripts/LocalLevelRewards.as').read_text()
pending=Path('scripts/LocalPendingBoxes.as').read_text()
loot=Path('scripts/LocalCampaignLoot.as').read_text()
admin=Path('scripts/AdminUI.as').read_text()
def fn(s,n):
    m=re.search(r'(?:public|private|internal) static function '+n+r'\(',s);assert m,n
    start=m.start();j=s.index('{',m.end());k=j+1;depth=1;quote=None
    while depth:
        c=s[k]
        if quote:
            if c=='\\':k+=2;continue
            if c==quote:quote=None
        elif s.startswith('//',k):
            k=s.find('\n',k);continue
        elif s.startswith('/*',k):
            k=s.index('*/',k)+2;continue
        elif c in '"\'':quote=c
        elif c=='{':depth+=1
        elif c=='}':depth-=1
        k+=1
    return s[start:k]
def js(s):
    s=re.sub(r'//[^\n]*','',s)
    s=re.sub(r'(?:public|private|internal) static function ','function ',s)
    s=re.sub(r'for each\(var (\w+):[\w*]+ in ([^)]*)\)',r'for(var \1 of \2)',s)
    s=re.sub(r'\b(\w+):(?:String|Number|Boolean|Object|Array|int|uint|void|\*)(?=[,)=;{]| in )',r'\1',s)
    s=re.sub(r'\)\s*:(?:Boolean|Number|Object|Array|void|int|uint|String|\*)\s*\{','){',s)
    s=re.sub(r'catch\((\w+):Error\)',r'catch(\1)',s)
    s=re.sub(r'\b([\w.]+) is Array',r'Array.isArray(\1)',s)
    assert 'for each(' not in s and ' is Array' not in s,s
    return s
functions=lambda s,names:'\n'.join(js(fn(s,n)) for n in names)
# Call exact native admin entry, not a separate test-only grant.
assert 'LocalLevelRewards.adminSetLevel(dm,level,Number(LEVELS[level-1]))' in admin
assert 'if(due>0&&panelOrigin!="settings")closePanel();' in admin
assert 'finishProfileLevel(setProfileLevel(int(s)))' in admin
assert 'finishProfileLevel(setProfileLevel(Math.min(LEVELS.length,p.level+v)))' in admin
assert 'if(level==p.level)return 0;' in admin and 'if(level<p.level||level>LEVELS.length)' in admin
setter=fn(src,'adminSetLevel');claim=fn(src,'claim');stage=fn(src,'stage')
assert setter.index('dm.saveGuestData("admin level")')<setter.index('restore(dm);')
assert 'Math.max(3,oldLevel,int(dm.getLevelForXp(int(oldXP),1)),old?int(old.high):3)' in setter
assert 'if(prior===undefined)delete root[KEY];else root[KEY]=prior;' in setter
assert 'p.gold=' not in setter and 'p.tokens=' not in setter and 'if(next>high)LocalCampaignLoot.refillForEarnedXP(dm,Number(dm.getXpForLevel(high)),high)' in setter
assert '!local(dm)' in setter and 'p.level<int(row.level)' in claim
assert stage.index('queueThrough(dm,old,high,next)')<stage.index('schedule(dm)')
assert 'if(LocalPendingBoxes.fits(dm,[int(row.card)]))MechAdmin.localCampaignOpenChapterBox(box);' in claim
assert 'else sm.addScreen("screenGetItemsNoSpace");' in claim
with zipfile.ZipFile('reports/capture.zip') as z:
    xp={int(k):int(v) for k,v in json.loads(z.read('original_capture_clean.json'))['initial']['experience'].items()}
assert sorted(xp)==list(range(1,251))
code=r'''
const A=require("node:assert/strict");let assertions=0;
function eq(a,b){A.deepStrictEqual(a,b);assertions++}
function reject(f){A.throws(f);assertions++}
const int=x=>Number(x)|0,uint=x=>Number(x)>>>0;
const KEY="mechLevelRewards",PLATING=11841,PROTECTOR=13301,PKG="";
let issued={},visual=null,visualProfile=null,busy=false,schedules=0,opened=[],screens=[];
function local(dm){return dm.local===true;}
function trace(){}
function schedule(){schedules++}
function restore(dm){visual=null;visualProfile=null;if(state(dm)?.pending.length)schedule(dm)}
function getDefinitionByName(){return {getInstance(){return {screenTopBar:{refreshScreen(){}},addScreen(n){screens.push(n)}}}}}
const MechAdmin={localCampaignOpenChapterBox(n){opened.push(n)}};
const OfflineCatalog={imported(id){return [555,666,11841,13301].includes(id)},chapterRewardContains(id,legend){return legend?id===666:[555,666,11841,13301].includes(id)},boxPick(a,b,r,t){return r===.999?555:666}};
const LocalPendingBoxes=(()=>{
const KEY="mechPendingBoxQueue";
'''
code+=functions(pending,['queue','backup','restore','fits','valid','enqueue','claimable','peek','consume','verify'])
code+='\nreturn {backup,restore,fits,enqueue,claimable,peek,consume,verify};})();\n'
code+='const LocalCampaignLoot=(()=>{'+functions(loot,['refillForEarnedXP'])+';return {refillForEarnedXP};})();\n'
code+=functions(src,['state','goldFor','slotsFor','boxFor','queueThrough','stage','adminSetLevel','claim'])
code+='\nconst xp='+json.dumps(xp)+';\n'
code+=r'''
const levelFor=x=>Object.keys(xp).map(Number).filter(n=>xp[n]<=x).at(-1)||0;
let saved,fail,invalidRead,full;
function fixture(level,st=undefined){
    const p={level,XP:xp[level],lastLevel:level,gold:1000,tokens:17,tokens_bonus:10,totalXPGained:4321,
       battleCredits:25,freePackages:[],inventorySizeState:{maxSize:100,isInGracePeriod(){return false}},
       get hasPandingLevelUp(){return this.levelUpData!=null},levelUpData:null,
       getFreePackagesString(){return this.freePackages.join(",")},
       getFreePackageAmount(id){return this.freePackages.filter(n=>n===id).length}};
    const root={profile:{XP:p.XP,level:p.level,gold:p.gold,tokens:p.tokens,freePackages:"",battleCredits:p.battleCredits,lastBattleCreditAddon:123456}};
    if(st!==undefined)root[KEY]=structuredClone(st);
    fail=0;invalidRead=0;full=false;visual=null;visualProfile=null;busy=false;schedules=0;opened=[];screens=[];
    saved=structuredClone(root);
    const dm={local:true,myProfile:p,lastBattleCreditAddon:123456,battleCreditsManager:{battleCreditsMax:80,setBattleCreditsToMax(){p.battleCredits=80}},guestSharedObject:{data:root,flush(){if(fail-->0)return "pending";saved=structuredClone(root);return "flushed"}},
        itemsDB:Object.fromEntries([555,666,PLATING,PROTECTOR].map(id=>[id,{type:"torso"}])),
        getXpForLevel(l){return xp[l]},getLevelForXp(x){return levelFor(x)},getGacheMachine(i){return i?{id:i}:null},
        getGeneralSetting(){return 1},getNumOfInventoryItemsForInventorySize(){return full?p.inventorySizeState.maxSize:0},
        saveGuestData(){root.profile={XP:p.XP,level:p.level,gold:p.gold,tokens:p.tokens,freePackages:p.getFreePackagesString(),battleCredits:p.battleCredits,lastBattleCreditAddon:this.lastBattleCreditAddon};if(invalidRead-->0)root.profile.XP=-1;}};
    return {dm,p,root};
}
function due(f,n){return adminSetLevel(f.dm,n,xp[n])}
function row(f){return f.root[KEY].pending[0]}
function claimDue(f){
 const r=row(f),d={newLevel:r.level,reset(){this.newLevel=0}};
 issued[d]=true;visual=d;visualProfile=f.p;f.p.levelUpData=d;eq(claim(f.dm,d),true);return d
}
for(let a=1;a<=250;a++)for(let b=1;b<=250;b++){
  const f=fixture(a);const high=Math.max(3,a),n=Math.max(0,b-high);
  eq(due(f,b),n);eq(f.root[KEY].high,Math.max(high,b));
  eq(f.root[KEY].pending.map(r=>r.level),Array.from({length:n},(_,i)=>high+1+i));
  eq(f.root.profile.XP,xp[b]);eq(f.root.profile.level,b);
  eq(f.p.gold,1000);eq(f.p.tokens,17);eq(f.p.battleCredits,n?80:25);eq(f.dm.lastBattleCreditAddon,123456);eq(f.p.totalXPGained,4321);
}
let f=fixture(6);eq(due(f,9),3);eq(f.root[KEY].pending.map(r=>r.level),[7,8,9]);
const row7=structuredClone(row(f));eq(f.p.battleCredits,80);f.p.battleCredits=15;eq(due(f,4),0);eq(f.root[KEY].high,9);
eq(due(f,9),3);eq(f.p.battleCredits,15);eq(row(f),row7);eq(f.root[KEY].pending.length,3);
full=true;const oldGold=f.p.gold,oldTok=f.p.tokens,oldCap=f.p.inventorySizeState.maxSize;
const previously=claimDue(f);eq(f.root[KEY].pending.map(r=>r.level),[8,9]);
eq(f.p.gold-oldGold,goldFor(7));eq(f.p.tokens-oldTok,2);eq(f.p.inventorySizeState.maxSize,oldCap);
eq(f.p.freePackages,[3]);eq(f.root.mechPendingBoxQueue,[{id:3,cards:[row7.card],source:"level-epic"}]);
eq(opened,[]);eq(screens,["screenGetItemsNoSpace"]);eq(LocalPendingBoxes.verify(f.dm),true);
const postClaim=structuredClone(f.root);eq(claim(f.dm,previously),true);eq(f.root,postClaim);
eq(due(f,6),0);eq(due(f,9),2);eq(f.root[KEY].pending.map(r=>r.level),[8,9]);eq(f.p.freePackages,[3]);
claimDue(f);claimDue(f);eq(f.root[KEY].pending,[]);eq(due(f,6),0);eq(due(f,9),0);
eq(f.p.freePackages,[3]);eq(f.p.tokens,oldTok+6);
eq(f.p.gold,oldGold+goldFor(7)+goldFor(8)+goldFor(9));eq(f.p.inventorySizeState.maxSize,oldCap+slotsFor(8));
// Existing pending and historical high survive migration + reentry.
f=fixture(250);eq(due(f,1),0);eq(f.root[KEY].high,250);eq(due(f,250),0);
f=fixture(90);f.p.XP=xp[100];eq(due(f,50),0);eq(f.root[KEY].high,100);eq(due(f,100),0);
f=fixture(199);eq(due(f,250),51);eq(f.root[KEY].pending.find(r=>r.level===200).card,PLATING);eq(f.root[KEY].pending.find(r=>r.level===250).card,PROTECTOR);
// Type and scope failure does not alter save. Durability failure rolls back
// exactly including prior queue; after retry only one set of levels is staged.
for(const kind of ["flush","read"]){
 f=fixture(6,{v:1,high:6,pending:[]});const before=structuredClone(f.root);
 if(kind==="flush")fail=1;else invalidRead=1;
 reject(()=>due(f,10));eq(f.root,before);eq(saved,before);eq(f.p.XP,xp[6]);eq(f.p.level,6);eq(f.p.lastLevel,6);eq(f.p.battleCredits,25);eq(f.dm.lastBattleCreditAddon,123456);eq(schedules,0);
 eq(due(f,10),4);eq(f.root[KEY].pending.map(r=>r.level),[7,8,9,10]);
}
f=fixture(6);let before=structuredClone(f.root);f.dm.local=false;reject(()=>due(f,10));eq(f.root,before);
f.dm.local=true;reject(()=>adminSetLevel(f.dm,10,xp[9]));eq(f.root,before);
f.p.levelUpData={};reject(()=>due(f,10));eq(f.root,before);
// Exact natural XP path stays on the same reducer, no arbitrary admin
// crossing inflation or regrant after a prior ADMIN lowers the level.
f=fixture(7);f.p.XP=xp[10];stage(f.dm,xp[7],7);eq(f.root[KEY].pending.map(r=>r.level),[8,9,10]);
f=fixture(6);due(f,9);due(f,6);f.p.XP=xp[10];stage(f.dm,xp[6],6);eq(f.root[KEY].pending.map(r=>r.level),[7,8,9,10]);eq(f.root[KEY].high,10);
console.log("PASS",assertions,"actual-source translated assertions, including 62,500 ADMIN level pairs, rollback, migration, full inventory & pending claim");
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'admin-level.js';p.write_text(code);subprocess.run(['node',str(p)],check=True)

if len(sys.argv)>1:
    sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
    found=False
    for tag,_,b in g.read_swf(sys.argv[1])[2]:
        if tag!=82:continue
        abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'MechAdmin' not in classes:continue
        assert 'setProfileLevel' in classes['MechAdmin'] and 'setLevel' not in classes['MechAdmin']
        i,=[k for k,v in names.items() if v[2]=='adminSetLevel']
        st,e,h=bodies[classes['MechAdmin']['setProfileLevel'][1]]
        r=g.Reader(abc,st);r.many(4);n=r.u();body=abc[r.p:r.p+n]
        assert b'\x46'+g.enc(i)+b'\x03' in body
        assert 'finishProfileLevel' in classes['MechAdmin']
        found=True
    assert found,'Live compiled AdminUI class missing'
    print('PASS: actual compiled MechAdmin.setProfileLevel invokes LocalLevelRewards.adminSetLevel; not dead legacy setter.')
