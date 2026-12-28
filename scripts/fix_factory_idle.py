"""AIR native idle factory queue guard. Run after normal native/admin patches.

Tutorial creates empty factory (recipe 0, count 0). Native int(0/0)
can produce a nonzero uint in AIR, making Collect replace Produce on the
flower menu. Return literal zero only for an empty queue, before division.
No queue, timing, wallet, inventory, tutorial or UI writes.
Usage: python3 scripts/fix_factory_idle.py in.swf [out.swf]
"""
import struct,sys,zlib
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
OWNER='BMBaseBuildingManager';METHOD='getNumberOfItemsReadyToBeCollected'
ORIGINAL=bytes.fromhex('d030d0d1469e0b0174d6d066cc08d146e10c0166a40674d7d066cc08d146e10c0166a206746304d0d3469f0b01742a63056204a274630660d996016206d2a1240046a005027363075d0d62076205a3460d01732a630848')
COUNT=bytes.fromhex('d066cc08d146e10c0166a206')
# iftrue skips pushbyte0/returnvalue and executes *exact* original body.
GUARD=COUNT+g.jump(3,0x11)+b'\x24\x00\x48'
EXPECTED=ORIGINAL[:2]+GUARD+ORIGINAL[2:]
def patch(src,dst):
 version,head,tags=g.read_swf(str(src));parts=[head];count=0
 for tag,whole,data in tags:
  if tag==82:
   idx=data.index(b'\0',4)+1;abc=data[idx:];names,cls,bodies=g.parse(abc)
   if OWNER in cls and METHOD in cls[OWNER]:
    start,end,header=bodies[cls[OWNER][METHOD][1]]
    r=g.Reader(abc,start);size=r.many(5)[-1];code=abc[r.p:r.p+size];rest=abc[r.p+size:end]
    assert [names[i][2] for i in (1100,1633,802,1438,1439)]==['state','getStructureState','itemFactoryItemsInQueue','getSecondsLeftToFinishProducingItems','getItemFactoryProductionTimeSecondsForPlayer']
    assert header==[3,9,4,5] and rest==b'\x00' and code==ORIGINAL and code.count(COUNT)==1
    body=b''.join(g.enc(v) for v in header)+g.enc(len(EXPECTED))+EXPECTED+rest
    abc=abc[:start]+body+abc[end:];g.parse(abc)
    data=data[:idx]+abc;whole=struct.pack('<HI',(tag<<6)|63,len(data))+data;count+=1
  parts.append(whole)
 assert count==1,count
 payload=b''.join(parts);dst.write_bytes(b'CWS'+bytes([version])+struct.pack('<I',len(payload)+8)+zlib.compress(payload,9))
 print('Native factory empty queue guard: one exact method, positive queue path byte-identical.')
if __name__=='__main__':
 src=Path(sys.argv[1]);dst=Path(sys.argv[2]) if len(sys.argv)>2 else src
 patch(src,dst)
