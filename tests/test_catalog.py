"""From repository root run python3 tests/test_catalog.py."""
import base64
import csv
import hashlib
import json
import re
import sys
import zlib
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path('scripts').resolve()))
import offline_catalog as c

assert hashlib.sha256(c.SOURCE.read_bytes()).hexdigest() == 'af2b0ed305df455e489dd5353d4941c9cac44004d858ef883f6c5cb011674bd8'
assert hashlib.sha256(c.CROSSWALK.read_bytes()).hexdigest() == 'b8f7fc4b912716311f0266a14dd223024d497f6fe46fbfa08a1d39786604a5e6'
original = c.original()
rows, ids, admin = c.catalog()
offline = {r['itemID']: r for r in rows}
assert len(rows) == len(ids) == len(offline) == 25261
assert len(admin) == 878
assert not set(offline) & c.native_ids()
assert max(offline) < 65536
assert set(c.v37_ids().values()) <= admin
assert len(set(ids.values())) == len(ids)
# Every serialized field agrees except the three necessary ID references.
for src_id, src in original.items():
    installed = offline[ids[src_id]]
    expected = src | {'itemID': ids[src_id], 'chainID': ids[src['chainID']]}
    if src['upgradeToItemID'] > 0:
        expected['upgradeToItemID'] = ids[src['upgradeToItemID']]
        nxt = offline[expected['upgradeToItemID']]
        assert nxt['chainID'] == installed['chainID']
        assert (nxt['specialStatus'], nxt['displayLevel']) > (installed['specialStatus'], installed['displayLevel'])
    assert expected == installed
    assert installed['chainID'] in offline
    assert not installed['isDeprecated']
    # Native category arrays only have indices 1..240.
    if installed['type'] in ('module','kit') and installed['specialStatus'] <= 3:
        assert 1 <= installed['level'] <= 240
# No duplicate chain power ratings (these would overwrite client lookup).
assert len({(r['chainID'], r['specialStatus'], r['displayLevel']) for r in rows}) == len(rows)
# The exact current item graphic exists in the v37 symbol index, no fallback.
with open('out/game/items/list.csv', encoding='utf-8-sig', newline='') as source:
    symbols = {(r['name'],r['library']):r['picture'] for r in csv.DictReader(source)}
for r in rows:
    if r['type'] not in c.TYPES.values():
        continue
    library = 'itemsLibrary' + ('1' if r['type'] in ('torso','leg','drone') else '2' if r['type'].endswith('Weapon') else '3')
    assert (r['_grp'],library) in symbols, (r['fullName'],r['_grp'],library)
    assert r['weight'] >= 0
    if symbols[(r['_grp'],library)] != 'yes':
        assert r['fullName'] == 'Vandal Rage' and r['_grp'] == 'topBlaster2E'
# Verify the user's example and the preserved old ID.
a = offline[ids[17470]]
assert a['fullName']=='Abomination' and a['itemID']==c.v37_ids()[('Abomination','sideWeapon',3)]
assert (a['_grp'], a['animation'], a['damageBase'], a['damageAddon'], a['costHeat'], a['costEnergy'], a['rangeBase'], a['rangeAddon']) == ('sideSuperRocketLauncher2D','rocketBarrage1',145,61,28,12,1,3)
assert ids[10105] != 10105 and 10105 in c.native_ids()  # Energy Capsule Unit must not turn into Advanced Teleporter.
# Round trip the precise binary string compiled into the SWF.
source = c.generate()
chunks = json.loads(re.search(r'new loaderClass\((\[.*?\])\.join',source).group(1))
colors=c.customization_records(rows)
assert c.decode(zlib.decompress(base64.b64decode(''.join(chunks)))) == rows+colors
assert len(colors)==18 and 913 in {r['itemID'] for r in colors}
assert all((r['_grp'],'itemsLibrary3') in symbols and symbols[(r['_grp'],'itemsLibrary3')]=='yes' for r in colors)
assert all(r['costTokens']>0 or r['costGold']==300 for r in colors)
assert next(r for r in colors if r['itemID']==913)['costTokens']==0
assert not {r['itemID'] for r in colors}&admin
assert 'if (!part.isDeprecated) all[part.itemID]=true;' in source
# Validate generated loot tables against recorded recipe descriptions, and
# independently against source level-1 rows. Never draw old IDs, high-level
# upgrade records, relics or deprecated items.
free, premium, factory = c.drop_pools(rows)
assert len(free)==111 and len(premium)==355
assert [len(x) for x in factory[1:]] == [39,111,39,39,14,14,11,39,72,210,27,24,21,39,4,138,45,59,34,355]
native=c.native_ids()
for p in [free,premium,*factory[1:]]:
    assert len(set(p))==len(p) and not set(p)&native
    assert all(offline[i]['displayLevel']==1 and not offline[i]['isDeprecated'] for i in p)
assert set(free)=={r['itemID'] for r in rows if r['type'] in c.EQUIPMENT and r['displayLevel']==1 and r['specialStatus'] in (0,1)}
assert set(premium)=={r['itemID'] for r in rows if r['type'] in c.EQUIPMENT and r['displayLevel']==1 and r['specialStatus'] in (2,3)}
for recipe, tiers, category in [
    (1,{0},c.EQUIPMENT),(2,{0,1},c.EQUIPMENT),(3,{0},c.EQUIPMENT),
    (4,{0},c.EQUIPMENT),(5,{0},c.BODY),(6,{0},c.WEAPON),(7,{0},c.SPECIAL),
    (8,{0},c.EQUIPMENT),(9,{1},c.EQUIPMENT),(10,{1,2},c.EQUIPMENT),
    (11,{1},c.BODY),(12,{1},c.WEAPON),(13,{1},c.SPECIAL),(14,{0},c.EQUIPMENT),
    (16,{2},c.EQUIPMENT),(17,{2},c.BODY),(18,{2},c.WEAPON),(19,{2},c.SPECIAL),(20,{2,3},c.EQUIPMENT),
]:
    expected={r['itemID'] for r in rows if r['type'] in category and r['displayLevel']==1 and r['specialStatus'] in tiers}
    assert set(factory[recipe])==expected
assert {offline[i]['fullName'] for i in factory[15]}=={'Power Unit'}
assert {offline[i]['specialStatus'] for i in factory[15]}=={0,1,2,3}
assert all(offline[i]['subType']=='power' for i in factory[15])
assert any(offline[i]['type']=='harpoon' for i in factory[13])
for name,expected in [('FREE',free),('PREMIUM',premium),('FACTORY',factory)]:
    literal=re.search(r'const '+name+r':Array=(.*?);',source).group(1)
    assert json.loads(literal)==expected
for name,tier,count in [('EPIC',2,138),('LEGENDARY',3,217)]:
    ids2=json.loads(re.search(r'const '+name+r':Array=(.*?);',source).group(1))
    assert len(ids2)==count and set(ids2)=={i for i in premium if offline[i]['specialStatus']==tier}
weights=json.loads(Path('data/offline_drop_weights.json').read_text())
assert 0 <= weights['premium_box_legendary'] <= 1
assert 0 <= weights['premium_pack_legendary'] <= 1
assert 'rarityRoll<(pack?PACK_LEGENDARY:BOX_LEGENDARY)?LEGENDARY:EPIC' in source
assert 'OfflineCatalog.boxPick(free||unclaimed,id==5,Math.random(),Math.random())' in Path('scripts/fix_admin_ui.py').read_text()
with zipfile.ZipFile('reports/capture.zip') as archive:
    recorded=json.loads(archive.read("original_capture_clean.json"))["initial"]
recipes=recorded['general']['baseBuildingDB']['structures']['3']
assert [(r['visualID'],r['title']) for r in recipes] == [(i,'itemFactory_'+name+'Title') for i,name in enumerate([
    'common','commonRare','quick','lowCost','commonTorsosLegs','commonWeapons','commonSpecials','superQuick','rare','rareEpic',
    'rareTorsosLegs','rareWeapons','rareSpecials','superCheap','powerKits','epic','epicTorsosLegs','epicWeapons','epicSpecials','epicLegend'
],1)]
assert {g['gachaMachineID']:g['costTokens'] for g in recorded['gachaMachinesData'] if g['gachaMachineID'] in (2,5)}=={2:75,5:335}
wrapper=Path('scripts/fix_admin_ui.py').read_text()
assert 'OfflineCatalog.boxPool(free||unclaimed)' in wrapper and 'OfflineCatalog.factoryPool(recipe)' in wrapper
assert 'OldItems.as' not in wrapper
assert 'applyGear' not in Path('scripts/fix_admin.py').read_text()
print('Passed all original shop/factory pools and recipe checks.')
print('ADMIN tier counts:', Counter(offline[i]['specialStatus'] for i in admin))
print('Passed all original record, graphics, chains and stable-ID checks.')
