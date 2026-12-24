"""From repository root run python3 tests/test_catalog.py."""
import sys
import json
from pathlib import Path
from collections import Counter

sys.path.insert(0,str(Path('scripts').resolve()))
import offline_catalog as catalog

items = json.loads(Path('data/items.json').read_text())['items']
expected = {(item['name'],tier) for item in items for tier in catalog.TIERS if tier in item}
variants = list(catalog.variants())
actual = {(row['fullName'],tier) for row,direct,tier,base,stats in variants}
assert actual == expected and len(actual)==len(variants)
assert len({r[0]['itemID'] for r in variants})==len(variants)
by_name = {(row['fullName'],tier):row for row,direct,tier,base,stats in variants}
for row,direct,tier,base,stats in variants:
    assert row['weight']>0 and row['grp']
    assert row['specialStatus']==[0,1,2,3,4,10][catalog.TIERS.index(tier)]
    for k in ('phyDmg','expDmg','eleDmg'):
        if k in stats:
            assert [row['damageBase'],row['damageBase']+row['damageAddon']]==stats[k]
    if 'range' in stats:
        assert [row['rangeBase'],row['rangeBase']+row['rangeAddon']]==stats['range']
assert by_name['Interceptor','rare']['HPBase']==274
assert by_name['Interceptor','divine']['HPBase']==884
assert by_name['Rusty Cyber Armor','divine']['weight']==370
assert by_name['EMP','divine']['costEnergy']==393
assert by_name['Heat Bomb','divine']['costHeat']==393
assert by_name['Platinum Grappling Hook','divine']['type']=='harpoon'
assert by_name['Charge Engine','divine']['rangeAddon']==7
assert by_name['Double Teleporter','legendary']['uses']==2
assert 'OfflineCatalog' in catalog.generate()
print(Counter(r[2] for r in variants))
