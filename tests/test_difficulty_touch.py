import sys
from pathlib import Path
s=Path('scripts/LocalDifficultyTouch.as').read_text()
assert 'tab.dispatchEvent(new MouseEvent(MouseEvent.CLICK,false,false))' in s
assert 'c.parent.setChildIndex(c,c.parent.numChildren-1)' in s and 'event.stopImmediatePropagation()' in s and 'c.x=nativeX' in s and 'killTweensOf(c)' in s
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMDataManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 r=g.Reader(abc,bodies[classes['BMScreenMissionDifficulty']['show'][1]][0]);n=r.many(5)[-1];code=abc[r.p:r.p+n]
 assert code.endswith(b'\x60'+g.enc(admin)+b'\x24\x20\xd0\xd0\x66'+g.enc(14613)+b'\x4f'+g.enc(admin+2)+b'\x03\x47')
 break
else:raise AssertionError('No native game ABC')
print('Native difficulty tab touch routing, no modification to original selectTab or unlock condition.')
