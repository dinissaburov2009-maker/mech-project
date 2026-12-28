"""Compiled map presentation hook exact native code and unchanged settlement."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
import fix_campaign_map_ledger as l
g=l.g

def readgame(path):
    for tag,_,data in g.read_swf(str(path))[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:];names,cl,b=g.parse(abc)
        if 'BMScreenMissionBaseMap' in cl:return abc,names,cl,b
    raise AssertionError('missing native tag')
def code(abc,cl,b,cls,m):
    st,en,header=b[cl[cls][m][1]];r=g.Reader(abc,st);r.many(4);n=r.u();return abc[r.p:r.p+n]
a,_,ac,ab=readgame('raw_assets/bmmClientCC.swf')
b,n,bc,bb=readgame(sys.argv[1])
methods={m:code(a,ac,ab,g.M,m) for m in ['destroyMapObject','refreshLootGoldAndXp','addProgress']}
orig=bytes.fromhex('46b54300');local=bytes.fromhex('29260202')
methods['destroyMapObject']=methods['destroyMapObject'].replace(orig,local,1)
methods['addProgress']=methods['addProgress'].replace(orig,local)
want=l.rewrite(n,methods)
assert all(code(b,bc,bb,g.M,m)==x for m,x in want.items())
# Original final payout block remains the former value_for(5/3/4) path.
c=code(b,bc,bb,g.M,'missionCompletedHandler')
admin,=[i for i,v in n.items() if v[2]=='MechAdmin']
value,=[i for i,v in n.items() if v[2]=='campaignValue']
for field in [3,4,5]:
    assert b'\x60'+g.enc(admin)+b'\x25'+g.enc(field)+b'\x46'+g.enc(value)+b'\x01' in c
for field in range(9,14):
    assert b'\x60'+g.enc(admin)+b'\x24'+bytes([field]) not in c
print('PASS exact compiled destroyMapObject, refreshLootGoldAndXp and scoped addProgress; native final gold/XP/token dispatch unchanged (field5 structure-only bonus).')
