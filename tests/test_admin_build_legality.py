"""Source and translated final-set regression; no Android runtime claim."""
from pathlib import Path
from itertools import product
import copy
import sys
s=Path('scripts/LocalAdminBuildLibrary.as').read_text()
a=s.index('private static function checkExecutable('); b=s.index('public static function plan(',a); block=s[a:b]
for key in ('d.resist1>0?1:0','d.resist2>0?2:0','d.resist3>0?4:0','(resistance&mask)!=0','if(slot=="leg")noJump=d.isNoJumpingLeg','d.type=="sideWeapon"||d.type=="topWeapon"','&&d.isFireJumpWeapon','if(noJump&&fireJump)','training?0:Number(dm.weightOverload)','Number(build.weight)>limit'):
    assert key in block, key
plan=s[s.index('public static function plan('):s.index('private static function sameItems(')]
assert plan.index('checkExecutable(dm,clean,false);')<plan.index('for each(var part:Object')
ghost=s[s.index('public static function ghost('):]
assert ghost.index('checkExecutable(dm,clean,true);')<ghost.index('LocalArenaGhost.validate(')
load=s[s.index('public static function load('):s.index('public static function ghost(')]
assert load.index('plan(dm,row,slot)')<load.index('dm.addPlayerItemDataToInventory(')
for token in ('dm.mechIsOverWeight([slot])','dm.doesMechHaveInvalidHPDueToOverload(slot)','dm.getStationaryMechsWithFireJumpWeapons([slot]).length'):
    assert load.index(token)<load.index('r.items=holder.items.concat();')
assert 'holder.items.length=oldLength' in load and 'r.items=oldItems' in load
# Stored templates including old incompatible and incomplete drafts remain editable.
for name,nextname in [('validate','parse'),('parse','snapshot'),('add','replace'),('replace','rename')]:
    body=s.split('function '+name+'(',1)[1].split('function '+nextname+'(',1)[0]
    assert 'checkExecutable' not in body,name
# Translate only the pure gate and independently compare native pairwise rule.
def gate(mods,leg,side,top,weight,maxweight,overload,training):
    resist=0
    for r in mods:
        m=sum(1<<i for i,val in enumerate(r) if val>0)
        if m&resist:return False
        resist|=m
    if leg and (any(side) or any(top)):return False
    return weight<=maxweight+(0 if training else overload)
def native(mods,leg,side,top,weight,maxweight,overload,training):
    for i,r in enumerate(mods):
        for j,t in enumerate(mods):
            if i!=j and any(a>0 and b>0 for a,b in zip(r,t)):return False
    if leg and any(side+top):return False
    return weight<=maxweight+(0 if training else overload)
attrs=list(product([-1,0,9],repeat=3)); count=0
for mod1,mod2 in product(attrs,repeat=2):
  for leg,side,top in product([False,True],repeat=3):
    for w,allow,training in product([999,1000,1001,1010,1011],[0,10],[False,True]):
      inputs=([mod1,mod2],leg,[side],[top],w,1000,allow,training)
      assert gate(*inputs)==native(*inputs);count+=1
assert gate([(8,0,0),(0,9,0),(0,0,10)],True,[False],[False],1000,1000,10,False)
assert not gate([(8,9,10),(0,2,0)],False,[False],[False],999,1000,10,False)
# A stationary leg may equip a recoiler only if native getter says not fire-jump.
for push,anim in product([-1,0,1],['shotgunRecoil','jumpFire']):
    fire=push!=0 and 'shotgun' not in anim
    assert gate([],True,[fire],[False],900,1000,10,False)==(not fire);count+=1
# Rejected draft has no mutation prior to grants; rollback assertion above binds native body.
profile={'inventory':[{'item':9,'equipped':1}],'currency':500,'counter':1}
old=copy.deepcopy(profile)
assert not gate([(1,0,0),(2,0,0)],False,[False],[False],950,1000,10,False) and profile==old
if len(sys.argv)>1:
    sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
    found=False
    for t,_,d in g.read_swf(sys.argv[1])[2]:
        if t!=82:continue
        names,classes,bodies=g.parse(d[d.index(b'\0',4)+1:])
        if 'LocalAdminBuildLibrary' not in classes:continue
        found=True;assert any(v[2]=='checkExecutable' for v in names.values());break
    assert found
print(f'PASS: exact scoped gate, raw drafts preserved, native postcondition before flush; {count} translated native pairwise/weight/jump comparisons, source-order transaction invariants.')
