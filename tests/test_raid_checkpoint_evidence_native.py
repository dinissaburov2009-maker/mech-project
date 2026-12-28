"""Exact compiled helper call order; not Android runtime evidence."""
import sys,runpy
from pathlib import Path
assert len(sys.argv)==2
m=runpy.run_path("tests/test_daily_quests_native.py");g=m["g"];parse=m["parse_with_static"]
for tag,_,b in g.read_swf(sys.argv[1])[2]:
    if tag!=82:continue
    a=b[b.index(b"\0",4)+1:];n,c,bodies=parse(a)
    if "LocalRaidMapSession" not in c:continue
    break
else:raise AssertionError("Missing compiled Raid map helper")
def body(name):
    start,_,_=bodies[c["LocalRaidMapSession"][name][1]]
    r=g.Reader(a,start);r.many(4);size=r.u()
    return a[r.p:r.p+size]
def pos(method,called,argc):
    x=body(method)
    ids=[i for i,v in n.items() if v[2]==called]
    p=[j for i in ids for op in (0x46,0x4f) for j in range(len(x)) if x.startswith(bytes([op])+g.enc(i)+bytes([argc]),j)]
    assert len(p)==1,(method,called,p)
    return p[0]
for k in ["evidenceHP","evidenceCells","evidenceValid","freshEvidence","nextEvidence","observed"]:
    assert body(k)
assert pos("begin","snapshot",3)<pos("begin","freshEvidence",4)<pos("begin","commit",2)
assert pos("beforeNativeSave","snapshot",3)<pos("beforeNativeSave","observed",5)<pos("beforeNativeSave","commit",2)
assert pos("settle","proof",5)<pos("settle","observed",5)<pos("settle","commit",2)
assert pos("observed","nextEvidence",5)>=0
assert "LocalArena.settle" not in Path("scripts/LocalRaidMapSession.as").read_text()
print("PASS compiled evidence capture after stable snapshot / full native terminal proof, before same atomic commit. No Android or original score assertion.")
