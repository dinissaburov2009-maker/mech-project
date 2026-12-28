"""Cold-start regression: apply captured six-slot capacity before reading any guest save."""
import copy,json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g

with zipfile.ZipFile('reports/capture.zip') as archive:
    general=json.loads(archive.read('original_capture_clean.json'))['initial']['general']
assert type(general['inventoryMaxMechs']) is int and general['inventoryMaxMechs']==6
assert general['mechsMax']==3  # battle-team cap remains different from inventory cap
src=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as').read_text()
assert 'inventoryMaxMechs:uint = 3;' in src
assert 'while(_loc6_ <= this.inventoryMaxMechs)' in src
src_player=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/mobiles/BMPlayerData.as').read_text()
assert 'this.mechStructures[_loc1_].mechWeight += _loc4_.weight;' in src_player

def native(path):
    for tag,_,b in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMDataManager' not in classes:continue
        def code(c,m):
            r=g.Reader(abc,bodies[classes[c][m][1]][0]);n=r.many(5)[-1];return abc[r.p:r.p+n]
        return names,code,abc
    raise AssertionError('No native game ABC')

names,native_code,abc=native(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
_,original,_=native('raw_assets/bmmClientCC.swf')
# Use native trait, not the dynamic JSON field with the same spelling.
assert names[6756][2]=='inventoryMaxMechs' and names[6756][0]==7
assert names[7288][2]=='createPlayerData' and names[7511][2]=='loadSharedObjectGuestData'
init=native_code('BMDataManager','initializeLocalMode')
capacity=b'\xd0\x24\x06\x61'+g.enc(6756)
assert init.startswith(b'\xd0\x30'+capacity)
assert init.count(capacity)==1
assert init.index(capacity)<init.index(b'\x4f'+g.enc(7511)+b'\x00')<init.index(b'\x4f'+g.enc(7288)+b'\x02')
# No suppression of checks or slot mutation. Original native weight calculation
# still reads the actual equipped items and adds their actual DB weights.
assert native_code('BMPlayerData','updateMechsWeight')==original('BMPlayerData','updateMechsWeight')
assert native_code('BMSocketManager','doGetInitialData_setGeneralParameters')==original('BMSocketManager','doGetInitialData_setGeneralParameters')

# Source-translated regression for the exact cold-start order. Preserve all
# row fields, including independently equipped higher slots and unequipped spares.
rows=[]
for slot in range(7):
    rows.append({'itemID':25607,'playerItemID':slot*3+5,'equipmentType':'torso','equipmentID':0,'equipped':slot,'power':850,'weight':318,'colorID':slot})
    rows.append({'itemID':9355,'playerItemID':slot*3+6,'equipmentType':'leg','equipmentID':0,'equipped':slot,'power':100,'weight':138,'colorID':slot})

# Weight calculation creates and indexes native structures as in the two methods.
def cold_load(capacity,rows):
    structures={i:{'weight':0} for i in range(1,capacity+1)}
    for item in rows:
        if item['equipped']>=1:
            structures[item['equipped']]['weight']+=item['weight']
    return structures

snapshot=copy.deepcopy(rows)
for i in [4,5,6]:
    fixture=[r for r in rows if r['equipped']<=3 or r['equipped']==i]
    try:cold_load(3,fixture)
    except KeyError as e:assert e.args[0]==i
    else:raise AssertionError('Expected saved higher slot to fail against old native capacity')
    assert cold_load(6,fixture)[i]['weight']==456
assert cold_load(6,[])=={i:{'weight':0} for i in range(1,7)}
assert cold_load(6,rows)=={i:{'weight':456} for i in range(1,7)}
assert rows==snapshot
print('Captured inventory capacity 6 initialized before native guest deserialization; unchanged weight checks, native server setter, 3/6 slot regression and valid saved item fields.')
