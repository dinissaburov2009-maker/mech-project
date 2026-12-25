"""Exact captured body stats, noncolliding complete chains, enemy-only dispatch."""
import sys,zlib
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
from offline_vehicles import records,power_rating,CHAINS
from offline_catalog import decode,SOURCE
rows,chains,mapping=records(); originals={r['itemID']:r for r in decode(zlib.decompress(SOURCE.read_bytes()))}; by={r['itemID']:r for r in rows}
assert len(rows)==1812 and len(chains)==6
for original,new in mapping.items():
    a,b=originals[original],by[new]
    assert all(a[k]==b[k] for k in a if k not in ('itemID','chainID','upgradeToItemID'))
    assert b['isDeprecated'] and not b['isInShop']
for kind,pair in chains.items():
    for ids,t in zip(pair,('torso','leg')):
        assert len(ids)==151 and all(by[id]['type']==t and power_rating(by[id])==i for i,id in enumerate(ids,1))
        assert all(by[id]['upgradeToItemID']==ids[i+1] for i,id in enumerate(ids[:-1]))
assert sum(by[c[57]]['HPBase'] for c in chains['tank:2'])==408
s=Path('scripts/OfflineOpponents.as').read_text(); p=Path('scripts/fix_admin_ui.py').read_text()
assert 'OfflineVehicles.body(dm,dm.battleSubType,element,pr)' in s and 'if(mechNo!=1)return false;parts=vehicle' in s
assert 'dm.computerMechStructures!=null' in s and 'isTutorialActive()' in s and 'isRaidInProgress()' in s
assert 'OfflineVehicles.install(menu[0],menu[2])' in p
if len(sys.argv)>1:
    import struct
    f=Path(sys.argv[1]).read_bytes(); raw=zlib.decompress(f[8:]) if f[:3]==b'CWS' else f[8:]
    assert b'OfflineVehicles' in raw and b'Vehicle record count' in raw
print('1812 original enemy-only vehicle records: all stats exact; six families, 151 PR levels; native-only route.')
