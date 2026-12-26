"""Native boss denial: preserve map bounce and avoid post-callback use-after-remove."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

def game(path):
    version,head,tags=g.read_swf(path)
    for i,(tag,_,data) in enumerate(tags):
        if tag!=82:continue
        at=data.index(b'\0',4)+1
        abc=data[at:];names,classes,bodies=g.parse(abc)
        if 'BMMapMech' in classes:return version,head,tags,i,abc,names,classes,bodies
    raise AssertionError('missing native game ABC')

b,n=map(game,sys.argv[1:3])
assert b[:2]==n[:2] and b[3]==n[3]
assert len(b[2])==len(n[2])
assert all(t1==t2 for i,(t1,t2) in enumerate(zip(b[2],n[2])) if i!=b[3])
assert b[5:7]==n[5:7] and b[7].keys()==n[7].keys()
mid=b[6]['BMMapMech']['stompingHandler'][1]
def body(s,mid):
    start,end,header=s[7][mid]; return s[4][start:end]
def unpack(s,mid):
    start,end,header=s[7][mid]
    r=g.Reader(s[4],start); r.many(4); size=r.u()
    return tuple(header),s[4][r.p:r.p+size],s[4][r.p+size:end]
different=[m for m in b[7] if body(b,m)!=body(n,m)]
assert different==[mid],different
h0,c0,t0=unpack(b,mid);h,c,t=unpack(n,mid)
assert h==(6,*h0[1:]) and t==t0==b'\0'
assert len(c0)==300 and len(c)==309
assert b[5][9012][2]=='mcMech'
guard=bytes.fromhex('d066b44620130d0000')
assert c[286:295]==guard and c[295:]==c0[286:]
assert c[:148]==c0[:148] and c[152:268]==c0[152:268] and c[272:286]==c0[272:286]
def target(code,at):
    return at+4+int.from_bytes(code[at+1:at+4],'little',signed=True)
assert target(c,148)==target(c,268)==308 and c[308]==0x47
assert target(c,277)==286 and target(c,291)==308
assert c[281:286]==bytes.fromhex('d04fbd4600') # callback first
assert c[295:308]==bytes.fromhex('d060fb9301d066b6464fcb4602') # alive actor only
print(f'PASS: exactly one of {len(b[7])} native method bodies changed; callback/frame branches, null guard, living actor stand and all other SWF tags preserved.')
