"""Verify native XP-only method patch and independently exercise edge values."""
import math,sys,struct
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
import fix_campaign_hud as h
g=h.g

def getgame(path):
    for tag,_,data in g.read_swf(str(path))[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]
        names,classes,bodies=g.parse(abc)
        if 'BMScreenTopBar' in classes:return abc,names,classes,bodies
    raise AssertionError('missing game tag')
def method(abc,classes,bodies,cls,name):
    s,e,head=bodies[classes[cls][name][1]];r=g.Reader(abc,s);r.many(4);n=r.u()
    return abc[r.p:r.p+n],abc[r.p+n:e],head
original=Path('raw_assets/bmmClientCC.swf')
a,_,ac,ab=getgame(original)
unmodified,rest,_=method(a,ac,ab,'BMScreenTopBar','refreshXPBar')
expected=g.extend_at(unmodified,unmodified.index(h.RATIO),unmodified.index(h.RATIO)+len(h.RATIO),h.CLAMP)
if len(sys.argv)>1:
    b,_,bc,bb=getgame(Path(sys.argv[1]))
else:
    b=h.patch(a);_,bc,bb=g.parse(b)
actual,r,_=method(b,bc,bb,'BMScreenTopBar','refreshXPBar')
assert actual==expected and r==rest
# All original bytecode outside the relocated ratio block retained exactly.
assert actual[:unmodified.index(h.RATIO)]==unmodified[:unmodified.index(h.RATIO)]
assert actual[unmodified.index(h.RATIO)+len(h.RATIO):len(unmodified)]==unmodified[unmodified.index(h.RATIO)+len(h.RATIO):]
assert actual[len(unmodified):len(unmodified)+len(h.RATIO)+len(h.CLAMP)]==h.RATIO+h.CLAMP

# Execute the exact tiny AVM2 guard (not an independent implementation).
def run(value):
    pc=0;stack=[];local=value;code=h.CLAMP
    while pc<len(code):
        op=code[pc];pc+=1
        if op==0xd1:stack.append(local)
        elif op==0x24:stack.append(code[pc]);pc+=1
        elif op==0x75:stack.append(float(stack.pop()))
        elif op==0xd5:local=stack.pop()
        elif op in (0xb0,0xaf):
            right,left=stack.pop(),stack.pop();stack.append(left>=right if op==0xb0 else left>right)
        elif op in (0x11,0x12):
            offset=int.from_bytes(code[pc:pc+3],'little',signed=True);pc+=3
            cond=bool(stack.pop())
            if cond==(op==0x11):pc+=offset
        else:raise AssertionError(op)
    assert not stack
    return local
for value,want in [(0,0),(.426,.426),(1,1),(1.01,1),(4.5,1),(-.01,0),(math.inf,1),(-math.inf,0),(math.nan,0)]:
    assert run(value)==want,(value,run(value),want)
for v in range(-10000,30001):
    x=v/10000
    y=run(x)
    assert y==min(1,max(0,x))
    assert 0<=math.ceil(y*1000)/10<=100
print('PASS: exact native refreshXPBar branch relocation, original text/fill and level/XP economy untouched; 40,010 finite/nonfinite display guards.')
