"""Exact native bytecode trampoline regression for local Arena taunt repair."""
from pathlib import Path
import sys,textwrap
ROOT=Path(__file__).resolve().parents[1]
# Optional repository root holds original native artifact/tool reader.
NATIVE=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT
import os
os.chdir(NATIVE)
sys.path.insert(0,str(NATIVE/"tools"))
import local_campaign as game
source=(ROOT/"scripts/fix_admin_ui.py").read_text()
i=source.index("    def taunt_access(");j=source.index("    start,end,header,code,rest=method('BMScreenBattle','activateTaunt')",i)
# Only test the actual patch routine, use synthetic helper multiname indexes
# whose widths match native helper indexes; full native build resolves names.
cls=24000
idx={'localArenaTauntView':24001,'localArenaTauntAnimations':24002}
env={'game':game,'cls':cls,'byname':idx.__getitem__}
exec(textwrap.dedent(source[i:j]),env)
patch=env['taunt_access']
v,h,t=game.read_swf(str(NATIVE/"raw_assets/bmmClientCC.swf"))
for kind,whole,tag in t:
 if kind!=82: continue
 abc=tag[tag.index(b'\0',4)+1:]
 names,classes,bodies=game.parse(abc)
 if 'BMScreenBattle' in classes:break
else:raise AssertionError('missing native battle')
assert names[8749][2]=='mechView' and names[6719][2]=='getActiveAnimations'
def native(method):
 start,end,header=bodies[classes['BMScreenBattle'][method][1]]
 r=game.Reader(abc,start);r.many(4);size=r.u()
 assert abc[r.p:r.p+2]==b'\xd0\x30' and abc[r.p+size:end]==b'\x00'
 return abc[r.p:r.p+size]
def signed(a):return int.from_bytes(a,'little',signed=True)
def verify(old,new,spans):
 locations=[]
 for seq,name,local,count in spans:
  for k in range(len(old)):
   if old[k:k+len(seq)]==seq:locations.append((k,seq,name,local))
  assert len([x for x in locations if x[1]==seq])==count
 changed={k for at,seq,_,_ in locations for k in range(at,at+len(seq))}
 assert all(old[k]==new[k] for k in range(len(old)) if k not in changed)
 for at,seq,name,local in locations:
  assert new[at]==0x10 and new[at+4]==0x09
  target=at+4+signed(new[at+1:at+4]);assert target>=len(old)
  expression=(b'\x63'+game.enc(local) if name=='localArenaTauntView' else b'')+b'\x60'+game.enc(cls)+b'\xd0\x62'+game.enc(local)+b'\x46'+game.enc(idx[name])+b'\x02'
  assert new[target:target+len(expression)]==expression
  back=target+len(expression)+len(seq)
  assert new[target+len(expression):back]==b'\x02'*len(seq)
  assert new[back]==0x10 and back+4+signed(new[back+1:back+4])==at+4
 # Every authored message, switch and native animation remains byte-identical.
 assert new[len(old)-1]==old[-1]==0x47
 return len(locations)
old=native('activateTaunt');assert len(old)==1554
view=bytes.fromhex('2a630766ad44');anim=bytes.fromhex('620846bf3400')
new=patch(old,view,'localArenaTauntView',7,1,True)
new=patch(new,anim,'localArenaTauntAnimations',8,1)
n=verify(old,new,[(view,'localArenaTauntView',7,1),(anim,'localArenaTauntAnimations',8,1)])
old=native('chatBubblesHandler');assert len(old)==339
chat=bytes.fromhex('2a630466ad44');new=patch(old,chat,'localArenaTauntView',4,2,True)
n+=verify(old,new,[(chat,'localArenaTauntView',4,2)])
assert n==4
print('PASS 4 exact native bytecode expression substitutions and all untouched original branches/message/animation bytes.')
