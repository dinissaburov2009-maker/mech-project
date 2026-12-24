"""From repository root run python3 tests/test_catalog.py."""
import base64
import csv
import hashlib
import json
import re
import sys
import zlib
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
assert c.decode(zlib.decompress(base64.b64decode(''.join(chunks)))) == rows
assert 'OfflineCatalog.imported(it.itemID)' in Path('scripts/fix_admin_ui.py').read_text()
assert 'OfflineCatalog.imported(part.itemID)' in Path('scripts/fix_admin_ui.py').read_text()
print('ADMIN tier counts:', Counter(offline[i]['specialStatus'] for i in admin))
print('Passed all original record, graphics, chains and stable-ID checks.')
