"""Exact native report argument and scope; no native battle logic rewritten."""
import sys,runpy
assert len(sys.argv)==3,(sys.argv,"pre report game.swf","post report game.swf")
before,after=sys.argv[1:]
sys.argv=['test',after]
m=runpy.run_path('tests/test_daily_quests_native.py');g=m['g'];parse=m['parse_with_static']
def chunks(path):
    out=[]
    for tag,whole,b in g.read_swf(path)[2]:
        if tag==82:
            a=b[b.index(b"\0",4)+1:];n,c,bo=parse(a);out.append((a,n,c,bo))
    return out
a=chunks(before);b=chunks(after)
old=next(v for v in a if "BMScreenBattle" in v[2])
new=next(v for v in b if "BMScreenBattle" in v[2])
def code(v,cls,method):
    a,n,c,bo=v;start,_,_=bo[c[cls][method][1]]
    r=g.Reader(a,start);h=r.many(5)
    return a[r.p:r.p+h[-1]]
def body(v,k):
    a,n,c,bo=v;start,end,_=bo[k];return a[start:end]
assert old[1]==new[1] and set(old[3])==set(new[3])
mid=new[2]["BMScreenBattle"]["finishBattleVSComputerLocally"][1]
diff=[k for k in old[3] if body(old,k)!=body(new,k)]
assert diff==[mid],diff
n=new[1];admin,=[i for i,v in n.items() if v[2]=="MechAdmin"]
assert n[10503][2]=="_battleResult" and n[10553][2]=="_battleReport" and n[admin+9][2]=="finishArenaLocal"
p=b"\x60"+g.enc(admin)+b"\xd0\xd0\x66"+g.enc(10503)
oldprefix=p+b"\x46"+g.enc(admin+9)+b"\x02\x12\x01\x00\x00\x47"
newprefix=p+b"\xd0\x66"+g.enc(10553)+b"\x46"+g.enc(admin+9)+b"\x03\x12\x01\x00\x00\x47"
z=code(old,"BMScreenBattle","finishBattleVSComputerLocally");zz=code(new,"BMScreenBattle","finishBattleVSComputerLocally")
assert z[2:2+len(oldprefix)]==oldprefix
assert zz==z[:2]+newprefix+z[2+len(oldprefix):]
# The native arena fallback remains unchanged and receives no report.
helper=next(v for v in b if "LocalRaidMapSession" in v[2])
def one(cls,which,called,argc):
    x=code(helper,cls,which);ids=[i for i,v in helper[1].items() if v[2]==called]
    p=[j for i in ids for op in (0x46,0x4f) for j in range(len(x)) if x.startswith(bytes([op])+g.enc(i)+bytes([argc]),j)]
    assert len(p)==1,(cls,which,called,p)
    return p[0]
assert one("MechAdmin","finishArenaLocal","battleResult",4)<one("MechAdmin","finishArenaLocal","finishLocally",2)
assert one("LocalRaidMapSession","battleResult","stageReport",3)<one("LocalRaidMapSession","battleResult","finishBattleVSComputerSuccess",7)
assert one("LocalRaidMapSession","beforeNativeSave","observed",5)<one("LocalRaidMapSession","beforeNativeSave","linkReport",4)<one("LocalRaidMapSession","beforeNativeSave","commit",2)
assert one("LocalRaidMapSession","settle","proof",5)<one("LocalRaidMapSession","settle","linkReport",4)<one("LocalRaidMapSession","settle","commit",2)
print("PASS exact private native report argument; only one original game method differs, Arena fallback unchanged, Raid projection before same atomic commit. No runtime score assertion.")
