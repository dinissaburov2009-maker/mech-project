#!/usr/bin/env python3
"""Native presentation-only fix for XP across level boundaries.

The original handler refreshes the old level interval before advancing the
displayed level. Clamp its ratio before both percentage text and BMBar.setFill.
No change to earned XP, threshold table, level change, reward or save logic.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

# Original (currentXP - base) / (max - base), convert_d, setlocal1.
RATIO=bytes.fromhex('d0669076d0668b76a1d0668c76d0668b76a1a375d5')
# Guard NaN/negative before testing upper bound. Comparisons with NaN
# are false; +infinity clamps to 1, -infinity to 0.
ZERO=bytes.fromhex('240075d5')
ONE=bytes.fromhex('240175d5')
CLAMP=bytes.fromhex('d12400b0')+g.jump(len(ZERO),0x11)+ZERO+bytes.fromhex('d12401af')+g.jump(len(ONE),0x12)+ONE
def patch(abc):
    names,classes,bodies=g.parse(abc)
    assert names[15120][2]=='_currentXP' and names[15115][2]=='_currentLevelXPBase' and names[15116][2]=='_currentLevelXPMax'
    i=classes['BMScreenTopBar']['refreshXPBar'][1]
    assert i==12188
    start,end,header=bodies[i];r=g.Reader(abc,start);r.many(4);size=r.u()
    code=abc[r.p:r.p+size];rest=abc[r.p+size:end]
    assert rest==b'\x00' and code.count(RATIO)==1
    at=code.index(RATIO)
    # The entire native method's branch destinations and original text/fill
    # bytes stay at their offsets. Only the ratio block is moved to the tail.
    new=g.extend_at(code,at,at+len(RATIO),CLAMP)
    header[0]=max(header[0],5)
    body=b''.join(map(g.enc,header))+g.enc(len(new))+new+rest
    abc=abc[:start]+body+abc[end:];g.parse(abc)
    return abc

def run(path):
    version,head,tags=g.read_swf(str(path));parts=[head];count=0
    for tag,whole,data in tags:
        if tag==82:
            at=data.index(b'\0',4)+1;abc=data[at:]
            if 'BMScreenTopBar' in g.parse(abc)[1]:
                data=data[:at]+patch(abc);whole=g.struct.pack('<HI',(82<<6)|63,len(data))+data;count+=1
        parts.append(whole)
    assert count==1
    body=b''.join(parts);Path(path).write_bytes(b'CWS'+bytes([version])+g.struct.pack('<I',len(body)+8)+g.zlib.compress(body,9))
    print('Native XP display: clamps invalid/old-level ratio to 0..1, unchanged XP/rewards/level handlers.')
if __name__=='__main__':run(Path(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF))
