"""Exact native Raid-only stomp tutorial suppression; campaign original unchanged."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g

def method(p):
 for tag,_,b in g.read_swf(p)[2]:
  if tag!=82:continue
  abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenBattle' not in classes:continue
  r=g.Reader(abc,bodies[classes['BMScreenBattle']['initStompUnlocked'][1]][0]);size=r.many(5)[-1];return names,abc[r.p:r.p+size]
 raise AssertionError('missing native battle')
n0,old=method('raw_assets/bmmClientCC.swf');n,new=method(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
assert len(old)==103
name=lambda k: next(i for i,v in n.items() if v[2]==k)
reset=b'\xd0\x27\x68'+g.enc(name('_stompUnlocked_displayNow'))
assert old.count(reset)==2
call=b'\x60'+g.enc(name('MechAdmin'))+b'\x46'+g.enc(name('localRaidMapActive'))+b'\x00'
prefix=call+g.jump(len(reset)+1,0x12)+reset+b'\x47'
assert new==old[:2]+prefix+old[2:]
print('PASS exact original 103-byte stomp method untouched outside owned local Raid; only display flag reset.')
