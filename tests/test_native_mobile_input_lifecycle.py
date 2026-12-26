"""Native mobile lifecycle: preserve valid effects and skip detached references."""
import sys,struct
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g

def methods(path):
 for tag,_,data in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreensManager' not in classes:continue
  def body(m):
   r=g.Reader(abc,bodies[classes['BMScreensManager'][m][1]][0]); size=r.many(5)[-1];return abc[r.p:r.p+size]
  return names,body
 raise AssertionError('No game ABC')
_,original=methods('raw_assets/bmmClientCC.swf')
names,current=methods(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
def n(key):
 x,=[i for i,v in names.items() if v[2]==key];return g.enc(x)
old=original('mouseDownDetector')
a=bytes.fromhex('d0620d66e2ab0166d9ab01620d66e3ab0166d9ab0166e4ab014fe5ab0100d066cf3e2cf20f620d66e2ab012c90c902620d66e3ab0155024ff3950101')
assert old.count(a)==1
expected=old.replace(a,g.pad(b'\x60'+g.enc(admin)+b'\xd0\x62\x0d\xd0\x66'+g.enc(8015)+b'\x4f'+n('localNativeMouseDownEffect')+b'\x03',len(a)))
for tooltip,flag in [('e0',b'\x26'),('e1',b'\x27')]:
 a=bytes.fromhex('d0d066a03d66857666'+tooltip+'ab01d066a03d66857666d802d066a03d66857666d90246fb3e03')
 assert expected.count(a)==1
 expected=expected.replace(a,g.pad(b'\x60'+g.enc(admin)+b'\xd0'+flag+b'\x46'+n('localNativeTopBarXPTooltip')+b'\x02',len(a)))
assert current('mouseDownDetector')==expected and len(expected)==len(old)==9884
old=original('mouseUpDetectorSub');expected=old
for ref,a in [(b'\xd2',bytes.fromhex('d0d266e2ab0166d9ab01d266e3ab0166d9ab0166e4ab014fe6ab0100')),(b'\x62\x09',bytes.fromhex('d0620966e2ab0166d9ab01620966e3ab0166d9ab0166e4ab014fe6ab0100'))]:
 assert expected.count(a)==1
 expected=expected.replace(a,g.pad(b'\x60'+g.enc(admin)+b'\xd0'+ref+b'\x4f'+n('localNativeMouseUpEffect')+b'\x02',len(a)))
assert current('mouseUpDetectorSub')==expected and len(expected)==len(old)==8665
for unchanged in ('isButtonInCoordinates','isButtonInCoordinates_insideHolder','isSpriteInCoordinates'):
 assert current(unchanged)==original(unchanged),unchanged
# R4 already patches click/target selection for unrelated clan routes. This
# patch must never add any of its new helper calls to those methods.
for untouched in ('mouseClickDetector','getTargetScreens'):
 code=current(untouched)
 for h in ('localNativeMouseDownEffect','localNativeMouseUpEffect','localNativeTopBarXPTooltip'):
  assert b'\x46'+n(h) not in code and b'\x4f'+n(h) not in code
s=Path('scripts/fix_admin_ui.py').read_text()
start=s.index('private static function localNativeEffectTarget');helper=s[start:s.index('private static const QUESTS:String',start)]
assert '!(ref.button in owner)' in helper and '!("buttonCore" in target)' in helper
assert 'owner.parent' in helper and 'owner.stage' in helper and 'target.parent' in helper and 'target.stage' in helper
assert 'after.owner!==hit.owner||after.target!==hit.target||after.core!==hit.core' in helper
assert 'ref.owner!==hit.owner||ref.target!==hit.target||ref.core!==hit.core' in helper
assert 'hit.core.hitAreaMouseDownSub();' in helper and 'hit.core.hitAreaMouseUpSub();' in helper
assert 'if(!holder||!holder.parent)return false;' in helper and 'sm.isSpriteInCoordinates' in helper
assert 'catch(' not in helper # genuine native callback failures stay visible
# Extract authored symbol placement names. Hangar Clone439 HAS XP, Base
# Clone2 symbol415 genuinely lacks it. Never claim the former is proved absent.
class Bits:
 def __init__(self,d,p):self.d=d;self.i=p*8
 def n(self,num,signed=False):
  v=0
  for _ in range(num):v=(v<<1)|(self.d[self.i//8]>>(7-self.i%8)&1);self.i+=1
  return v-(1<<num) if signed and num and v>>(num-1) else v
 def matrix(self):
  if self.n(1):z=self.n(5);self.n(z,True);self.n(z,True)
  if self.n(1):z=self.n(5);self.n(z,True);self.n(z,True)
  z=self.n(5);self.n(z,True);self.n(z,True);return (self.i+7)//8
T=g.read_swf('raw_assets/bmmClientCC.swf')[2]
def placements(sym):
 d=next(x for t,w,x in T if t==39 and struct.unpack_from('<H',x)[0]==sym)
 names=[];p=4
 while p<len(d):
  h=struct.unpack_from('<H',d,p)[0];p+=2;l=h&63;t=h>>6
  if l==63:l=struct.unpack_from('<I',d,p)[0];p+=4
  q=d[p:p+l];p+=l
  if t not in (26,70):continue
  f=q[0];o=4 if t==70 else 3
  if f&2:o+=2
  if f&4:o=Bits(q,o).matrix()
  if f&8:
   b=Bits(q,o);a=b.n(1);m=b.n(1);k=b.n(4)
   if m:[b.n(k,True) for _ in range(4)]
   if a:[b.n(k,True) for _ in range(4)]
   o=(b.i+7)//8
  if f&16:o+=2
  if f&32:names.append(q[o:q.index(0,o)].decode())
 return names
assert 'mcLevelAndXp' in placements(439) and 'mcLevelAndXp' not in placements(415)
# Lifecycle model: real held press keeps exact core identity; removed/same-name
# replacement, recreated button/core, and absent target never receive stale up.
class Core:
 def __init__(self):self.events=[]
 def down(self):self.events.append('down')
 def up(self):self.events.append('up')
class Button:
 def __init__(self):self.core=Core();self.live=True
class Screen:
 def __init__(self):self.button=Button();self.live=True

def target(s):
 return (s,s.button,s.button.core) if s and s.live and s.button and s.button.live and s.button.core else None

def release(s,old):
 hit=target(s)
 if hit and (old is None or all(x is y for x,y in zip(hit,old))):hit[2].up()
for mode in ('same','removed','replaced','button','core','missing'):
 sc=Screen();held=target(sc);held[2].down()
 if mode=='removed':sc.live=False
 if mode=='replaced':sc=Screen()
 if mode=='button':sc.button=Button()
 if mode=='core':sc.button.core=Core()
 if mode=='missing':sc.button=None
 release(sc,held)
 assert held[2].events==(['down','up'] if mode=='same' else ['down'])
 if target(sc) and mode!='same':assert target(sc)[2].events==[]
print('Native exact bytecode: null-safe effect lifecycle, preserved normal target/click router, optional authored XP holder, stale identity tests passed.')
