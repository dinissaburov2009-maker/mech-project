#!/usr/bin/env python3
"""Normalize missing/nonfinite native GreenSock repeat before int conversion.

Some AIR runtimes convert NaN/undefined to INT_MAX instead of AVM2's specified
zero. On valid values retain the original integer conversion (including -1,
finite positive repeats and number-compatible strings). No easing, duration,
callback or explicit repeat settings change.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

# Stack starts with raw value above the original assignment receiver.
# Double n, duplicate twice, subtract n-n. Finite n gives 0; NaN/Inf gives NaN.
# For invalid n pop it and push literal int zero; for finite n convert_i.
invalid=b'\x29\x24\x00'+g.jump(1)
NORMALIZE=b'\x75\x2a\x2a\xa1\x24\x00'+g.jump(len(invalid),0x13)+invalid+b'\x73'

# Native exact method IDs (constructors are iinit, omitted by helper's trait map).
SITES=[(3341,'TweenMax constructor',bytes.fromhex('5d0dd066860c66c6a101460d01'),bytes.fromhex('d066860c66c6a101')),
       (3342,'TweenMax.invalidate',bytes.fromhex('66c6a10173'),bytes.fromhex('66c6a101')),
       (3512,'TimelineMax constructor',bytes.fromhex('66c4a20173'),bytes.fromhex('66c4a201')),
       (3513,'TimelineMax.invalidate',bytes.fromhex('66c4a20173'),bytes.fromhex('66c4a201'))]

def patch(abc):
    names,classes,bodies=g.parse(abc)
    assert classes['TweenMax']['invalidate'][1]==3342 and classes['TimelineMax']['invalidate'][1]==3513
    assert names[20678][2]=='repeat' and names[20804][2]=='repeat' and names[13][2]=='int'
    edits=[]
    for idx,label,old,keep in SITES:
        start,end,header=bodies[idx];r=g.Reader(abc,start);r.many(4);size=r.u();code=abc[r.p:r.p+size];rest=abc[r.p+size:end]
        assert rest==b'\x00' and code.count(old)==1,label
        at=code.index(old); assert at<40
        # All original branches occur later in these simple assignments; no
        # exception ranges and no original control flow crosses insertion.
        revised=code[:at]+keep+NORMALIZE+code[at+len(old):]
        header[0]=max(header[0],6)
        body=b''.join(map(g.enc,header))+g.enc(len(revised))+revised+rest
        edits.append((start,end,body))
    for start,end,body in sorted(edits,reverse=True):abc=abc[:start]+body+abc[end:]
    g.parse(abc)
    return abc

def run(path):
    version,head,tags=g.read_swf(str(path));parts=[head];count=0
    for tag,whole,data in tags:
        if tag==82:
            at=data.index(b'\0',4)+1;abc=data[at:]
            if 'TweenMax' in g.parse(abc)[1] and 'TimelineMax' in g.parse(abc)[1]:
                data=data[:at]+patch(abc);whole=g.struct.pack('<HI',(82<<6)|63,len(data))+data;count+=1
        parts.append(whole)
    assert count==1
    body=b''.join(parts);Path(path).write_bytes(b'CWS'+bytes([version])+g.struct.pack('<I',len(body)+8)+g.zlib.compress(body,9))
    print('Native GreenSock repeat normalization: 4 exact constructors/invalidate sites; explicit finite repeat preserved.')
if __name__=='__main__':run(Path(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF))
