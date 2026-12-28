#!/usr/bin/env python3
"""Clamp the original native TopBar XP ratio; purely visual, no economy changes.

Run after scripts/fix_admin_ui.py. Keep native _maxXPReached and post-L250
raw-XP branches, text formatting/bitmaps/fill and animation/event dispatch.
The original ratio block lacks bounds/finite checks and can render >100%
for the frame before the native level threshold rebase. At the exact final
threshold, current baseline and upper bound coincide and 0/0 reaches BMBar.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

# Exact native getter expression, only in BMScreenTopBar.refreshXPBar.
ORIGINAL=bytes.fromhex('d0669076d0668b76a1d0668c76d0668b76a1a375d5')
METHOD='BMScreenTopBar'

def block(names):
    expected={15115:'_currentLevelXPBase',15116:'_currentLevelXPMax',15120:'_currentXP',19289:'Math',671:'min',672:'max'}
    assert all(names[i][2]==label for i,label in expected.items())
    def get(i):return b'\xd0\x66'+g.enc(i)
    def math_call(i):return b'\x46'+g.enc(i)+b'\x02'
    code=bytearray(); marks={}; fix=[]
    def emit(b):code.extend(bytes.fromhex(b) if isinstance(b,str) else b)
    def mark(name):assert name not in marks;marks[name]=len(code)
    def branch(op,target):
        fix.append((len(code),target));emit(bytes([op,0,0,0]))
    # local1 temporarily holds span; finite span check by x-x==0.
    emit(get(15116)+get(15115)+bytes.fromhex('a175d5'))
    emit('d1d1a12400');branch(0x14,'zero') # ifne
    emit('d12400');branch(0x17,'positive') # ifgt
    emit('d12400');branch(0x14,'zero')     # negative spans are malformed
    # Zero span: only a finite nonnegative relative XP is complete (100%).
    emit(get(15120)+get(15115)+bytes.fromhex('a175d5'))
    emit('d1d1a12400');branch(0x14,'zero')
    emit('d12400');branch(0x15,'zero') # iflt
    emit('240175d5');branch(0x10,'done')
    mark('positive')
    emit(get(15120)+get(15115)+bytes.fromhex('a1d1a375d5'))
    emit('d1d1a12400');branch(0x14,'zero')
    # Math.max(0, Math.min(1, ratio)); local1 remains Number, maximum stack 5.
    math=b'\x60'+g.enc(19289)
    emit(math+b'\x24\x00'+math+b'\x24\x01\xd1'+math_call(671)+math_call(672)+b'\x75\xd5')
    branch(0x10,'done')
    mark('zero');emit('240075d5');mark('done')
    for at,target in fix: code[at+1:at+4]=(marks[target]-at-4).to_bytes(3,'little',signed=True)
    return bytes(code)

def method(abc,cls,name):
    names,classes,bodies=g.parse(abc);s,e,h=bodies[classes[cls][name][1]]
    r=g.Reader(abc,s);r.many(4);n=r.u();return names,s,e,h,abc[r.p:r.p+n],abc[r.p+n:e]

def patch(abc):
    names,start,end,header,code,rest=method(abc,METHOD,'refreshXPBar')
    assert len(code)==215 and rest==b'\0' and code.count(ORIGINAL)==1
    at=code.index(ORIGINAL)
    # Existing branches into/out of original block retain exact offsets and
    # its original instruction boundaries. Put the finite-safe replacement
    # in an appended block, returning to native text formatting at its label.
    revised=g.extend_at(code[:at]+b'\x02'*len(ORIGINAL)+code[at+len(ORIGINAL):],at,at+len(ORIGINAL),block(names),before=True)
    header[0]=max(header[0],5)
    out=abc[:start]+b''.join(map(g.enc,header))+g.enc(len(revised))+revised+rest+abc[end:]
    g.parse(out)
    return out

def run(path):
    version,head,tags=g.read_swf(str(path));parts=[head];count=0
    for tag,whole,data in tags:
        if tag==82:
            at=data.index(b'\0',4)+1;abc=data[at:]
            if METHOD in g.parse(abc)[1]:
                data=data[:at]+patch(abc);whole=g.struct.pack('<HI',(82<<6)|63,len(data))+data;count+=1
        parts.append(whole)
    assert count==1
    body=b''.join(parts);result=b'CWS'+bytes([version])+g.struct.pack('<I',len(body)+8)+g.zlib.compress(body,9)
    tmp=path.with_suffix('.xp-ui.tmp');tmp.write_bytes(result);tmp.replace(path)
    print('Native TopBar XP visual ratio: finite clamp 0..100%, exact max threshold complete; XP/reward logic unchanged.')
if __name__=='__main__':run(Path(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF))
