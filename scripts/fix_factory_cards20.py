"""Extend exact native two-row card layout only for base regular 17–20 reveals.

Ordinary native ≤16 and all non-base screens are byte-identical. Base cards
17–20 use 9 or 10 columns and the same two-row native animation. Holder
scale preserves the existing 8-column width. Native reward arrays unaltered.
Run after compiled admin and idle-queue guard: python3 ... in.swf [out.swf]
"""
import struct,sys,zlib
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
OWNER='BMScreenItemCards';COL='getMaxCardsInRow';SCALE='setCardsHolderScale'
ORIG_COL=bytes.fromhex('d030d066ed6c24050d080000d0669b6c66931148d066ed6c24060d030000240348d066ed6c24080d030000240448d066ed6c240a0d030000240548d066ed6c240c0d030000240648d066ed6c240e0d030000240748240848')
ORIG_SCALE=bytes.fromhex('d030240175d5d046ef6c002402142600002f2275d5d0668960d066896066d902240aa061d902d066956cd066956c66d9022414a161d902d066a720d1618e9601d066a720d1618f9601d066906cd1618e9601d066906cd1618f960147')
COUNT=b'\xd0\x66'+g.enc(13933)
PACKAGE=b'\xd0\x66'+g.enc(13870)
EXTRA=b'\xd0\x66'+g.enc(13881)
BASE_OPEN=b'\x60'+g.enc(5510)+b'\x60'+g.enc(37)+b'\x66'+g.enc(18883)+b'\x46'+g.enc(8090)+b'\x01'
# Prefix returns 9 for17–18, 10 for19–20. All other paths jump to
# original first instruction. 0x0e ifngt (= <=), 0x0d ifnle (= >).
TAIL=COUNT+b'\x24\x12'+g.jump(3,0x0d)+b'\x24\x09\x48\x24\x0a\x48'
GUARD=TAIL
for expr,branch in reversed(((PACKAGE+b'\x24\x01',0x14),(EXTRA,0x11),(COUNT+b'\x24\x10',0x0e),(COUNT+b'\x24\x14',0x0d),(BASE_OPEN,0x12))):
 GUARD=expr+g.jump(len(GUARD),branch)+GUARD
EXPECT_COL=ORIG_COL[:2]+GUARD+ORIG_COL[2:]
GETCOL=b'\xd0\x46'+g.enc(13934)+b'\x00'
ADJUST=b'\xd1\x24\x08\xa2'+GETCOL+b'\xa3\x75\xd5'
SCALE_EXTRA=GETCOL+b'\x24\x08'+g.jump(len(ADJUST),0x0e)+ADJUST
SCALE_WRITE=bytes.fromhex('d066a720d1618e9601')
AT_SCALE=ORIG_SCALE.index(SCALE_WRITE)
EXPECT_SCALE=g.extend_at(ORIG_SCALE,AT_SCALE,AT_SCALE+len(SCALE_WRITE),SCALE_EXTRA,before=True)
def patch(src,dst):
 version,head,tags=g.read_swf(str(src));parts=[head];count=0
 for tag,whole,data in tags:
  if tag==82:
   idx=data.index(b'\0',4)+1;abc=data[idx:];names,cls,bodies=g.parse(abc)
   if OWNER in cls and COL in cls[OWNER]:
    assert [names[i][2] for i in (13933,13870,13881,5510,37,18883,8090,13934)]==['numCardsToDisplay','_packageID','_insertExtraCard','screensM','BMScreensManager','SCR_BASE_BUILDING_MAIN','isScreenOpened','getMaxCardsInRow']
    edits=[]
    for name,old,new,expected in [(COL,ORIG_COL,EXPECT_COL,[2,1,13,14]),(SCALE,ORIG_SCALE,EXPECT_SCALE,[3,2,13,14])]:
     start,end,header=bodies[cls[OWNER][name][1]];r=g.Reader(abc,start);size=r.many(5)[-1];code=abc[r.p:r.p+size];rest=abc[r.p+size:end]
     assert header==expected and rest==b'\x00' and code==old
     if name==COL:header=[max(2,header[0]),*header[1:]]
     body=b''.join(g.enc(v) for v in header)+g.enc(len(new))+new+rest;edits.append((start,end,body));count+=1
    for start,end,body in sorted(edits,reverse=True):abc=abc[:start]+body+abc[end:]
    g.parse(abc);data=data[:idx]+abc;whole=struct.pack('<HI',(tag<<6)|63,len(data))+data
  parts.append(whole)
 assert count==2,count
 payload=b''.join(parts);dst.write_bytes(b'CWS'+bytes([version])+struct.pack('<I',len(payload)+8)+zlib.compress(payload,9))
 print('Native compact 17–20 Base cards: two precise layout methods; original other paths preserved.')
if __name__=='__main__':
 src=Path(sys.argv[1]);dst=Path(sys.argv[2]) if len(sys.argv)>2 else src
 patch(src,dst)
