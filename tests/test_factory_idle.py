"""Verify native AIR empty-queue guard against the exact compiled input."""
import json,sys,zipfile,math
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()));import fix_factory_idle as fix
g=fix.g
base,patched=map(Path,sys.argv[1:3])
v,h,old=g.read_swf(str(base));v2,h2,new=g.read_swf(str(patched))
assert v==v2 and h==h2 and len(old)==len(new)
changes=[(a,b) for a,b in zip(old,new) if a[2]!=b[2]];assert len(changes)==1
(a,b),=changes;assert a[0]==b[0]==82
getabc=lambda d:d[d.index(b'\0',4)+1:]
x,y=getabc(a[2]),getabc(b[2]);names,classes,bodies=g.parse(x);n2,c2,b2=g.parse(y)
assert names==n2 and classes==c2 and bodies.keys()==b2.keys()
method=classes[fix.OWNER][fix.METHOD][1]
def body(abc,item):
 s,e,header=item;r=g.Reader(abc,s);size=r.many(5)[-1];code=abc[r.p:r.p+size];rest=abc[r.p+size:e];return header,code,rest
assert body(x,bodies[method])==([3,9,4,5],fix.ORIGINAL,b'\x00')
assert body(y,b2[method])==([3,9,4,5],fix.EXPECTED,b'\x00')
for m in bodies:
 if m!=method:assert body(x,bodies[m])==body(y,b2[m]),m
s,e,_=bodies[method];s2,e2,_=b2[method];assert x[:s]==y[:s2] and x[e:]==y[e2:]
assert fix.EXPECTED[2:2+len(fix.COUNT)]==fix.COUNT and fix.EXPECTED[2+len(fix.GUARD):]==fix.ORIGINAL[2:]
# AVM branch uses item count boolean, jumps over exactly pushbyte0/returnvalue.
branch=2+len(fix.COUNT);disp=int.from_bytes(fix.EXPECTED[branch+1:branch+4],'little',signed=True)
assert fix.EXPECTED[branch]==0x11 and disp==3 and fix.EXPECTED[branch+4:branch+7]==b'\x24\x00\x48'
assert branch+4+disp==2+len(fix.GUARD)
# The real tutorial's freshly built factory has zero item count and recipe.
source=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/basebuilding')
h=(source/'BMBaseBuildingTutorialHelper.as').read_text();f=h[h.index('public static function getTutorialBaseBuildingStateDataAfterBuildingItemFactory'):h.index('public static function getTutorialBaseBuildingStateDataAfterProducingFirstItem')]
assert '"queueFinishTime":0' in f and '"itemsInQueue":0' in f and '"itemTypeInQueue":0' in f
m=(source/'BMBaseBuildingManager.as').read_text();db=(source/'BMBaseBuildingDB.as').read_text()
assert 'return int(_loc7_ / _loc5_);' in m and 'if(param1 == 0)\n         {\n            return 0;' in db
# Independent model: original positive queue ready arithmetic vs unchanged
# branch, exact all 20 recorded production seconds and several discounts.
with zipfile.ZipFile('reports/capture.zip') as z:rules=json.loads(z.read('original_capture_clean.json').decode('utf-8-sig'))['initial']['general']['baseBuildingDB']
checks=0
def original(count,seconds,left):return max(seconds*count-left,0)//seconds
for recipe in rules['structures']['3']:
 for skill in (0,5,10,20,30,50):
  seconds=math.ceil(recipe['productionSeconds']*(100-skill)/100)
  for count in (1,2,3,4,10,30,100,1000):
   for left in (0,1,seconds-1,seconds,seconds+1,seconds*count-1,seconds*count,seconds*count+1):
    ready=original(count,seconds,left); assert 0<=ready<=count
    guarded=lambda count,t,left:0 if count==0 else original(count,t,left)
    assert guarded(count,seconds,left)==ready and guarded(0,0,left)==0 and guarded(0,seconds,left)==0
    checks+=1
print(f'Factory idle native PASS: one method changed, {len(bodies)-1} method bodies byte-identical; exact empty factory 0/0 avoided, {checks} positive queue model cases.')
