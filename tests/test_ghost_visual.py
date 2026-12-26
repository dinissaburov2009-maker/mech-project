"""Ghost-only exact power paint, stock avatar and non-ASCII HUD snapshot."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

def methods(path):
 for tag,_,data in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenBattleInterfaceTop' not in classes:continue
  def get(owner,method):
   s,e,h=bodies[classes[owner][method][1]];r=g.Reader(abc,s);r.many(4);n=r.u();return abc[r.p:r.p+n],h
  return names,get
 raise AssertionError('missing native ABC')
source=Path('scripts/LocalArenaMatch.as').read_text()
for a in ['matchPaint&&color==0','dm.getItemIDPowerColorID(row.item)','ghostParts(dm,valid,!raidPractice)','!ranked&&!raidPractice&&!transitionPractice&&ghostNick!=null&&fullCombat(dm)','player!=2||!ghostVisuals(data())','if(!field)throw Error','fallback.font="_sans"','screens().createMultipleTextsBitmap("battleInterfaceTop_player"+player+"Attributes",texts,"",top.mcIconsHolder)','finally{','field.embedFonts=originalEmbed;field.defaultTextFormat=originalDefault']:
 assert a in source,a
n,o=methods('raw_assets/bmmClientCC.swf');nn,a=methods(sys.argv[1]);admin,=[i for i,v in nn.items() if v[2]=='MechAdmin']
enc=g.enc;avatar,old_h=o('BMScreenBattleInterfaceTop','showAvatarImage');local=old_h[1]
helper,=[i for i,v in nn.items() if v[2]=='localGhostAvatarPve']
pre=b'\x60'+enc(admin)+b'\x46'+enc(helper)+b'\x00\x63'+enc(local)
original=bytes.fromhex('60852b66ef38');assert avatar.count(original)==1
expected=avatar[:2]+pre+avatar[2:].replace(original,g.pad(b'\x62'+enc(local),len(original)))
assert a('BMScreenBattleInterfaceTop','showAvatarImage')[0]==expected
bitmap,_=o('BMScreenBattleInterfaceTop','createTextsBitmapForMobile');native=bytes.fromhex('60862b2cc0d602d1a02cc1d602a0d22c01d066d4504fa43f04')
helper,=[i for i,v in nn.items() if v[2]=='localGhostNameBitmap'];guard=b'\x60'+enc(admin)+b'\xd0\xd1\xd2\x46'+enc(helper)+b'\x03'+g.jump(len(native),0x11)
at=bitmap.index(native);expected=g.extend_at(bitmap,at,at+len(native),guard,before=True)
assert a('BMScreenBattleInterfaceTop','createTextsBitmapForMobile')[0]==expected
print('PASS: ghost-only paint projection; exact native avatar condition and bitmap trampoline; no ranked/raid or template mutation.')
