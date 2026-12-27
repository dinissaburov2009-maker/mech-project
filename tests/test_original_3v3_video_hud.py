"""Cross-check original 3v3 guide tank HUDs with the captured catalog.

The video does not show selected difficulty. The exact matches with candidate
Normal rows are strong corroboration, not proof all observed figures are from
Normal or unchanged in 2026. Never promote effective multipliers into runtime
balance merely because the 2024 HUD fits them.
"""
import csv
import json
import math
import sys
import zipfile
import zlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from offline_catalog import decode, SOURCE
from offline_vehicles import CHAINS, power_rating

def read(path):
    with (ROOT / 'data' / path).open(newline='') as f:
        return list(csv.DictReader(f))

def key(row):
    return tuple(row[k] for k in ('chapter','path','mission'))

maps = read('original_3v3_video_map_index.csv')
hud = read('original_3v3_video_hud.csv')
assert len(maps) == len({key(r) for r in maps}) == 76
assert all(r['label_verified'] == '1' for r in maps)
assert Counter(int(r['chapter']) for r in maps) == dict(enumerate((7,11,10,11,11,16,10),1))
assert len(hud) == 284 and {key(r) for r in hud} == {key(r) for r in maps}
assert all(r['difficulty'] == 'not_shown' for r in maps+hud)
assert len({(r['source_seconds'],r['panel']) for r in hud}) == 284
triples={key(r) for r in hud if r['panel_count']=='3'}
assert triples=={('3','main','5'),('3','main','7'),('3','side','1'),('4','main','6'),('4','side','3'),('5','side','2')}
assert sum(r['panel_count']=='3' for r in hud)==18
assert sum(r['panel_count']=='2' for r in hud)==266
slots = {key(r): r['location'] for r in read('campaign_core_balance_review.csv') if r['story']=='3'}
with zipfile.ZipFile(ROOT / 'reports/capture.zip') as archive:
    campaign=json.loads(archive.read('original_capture_clean.json'))['initial']['general']['campaignMissionsData']['3']
chains={i:CHAINS[f'tank:{i}'] for i in (1,2,3)}
chain_ids=set(x for pair in chains.values() for x in pair)
records=decode(zlib.decompress(SOURCE.read_bytes()))
by={(r['chainID'],power_rating(r)):r for r in records if r['chainID'] in chain_ids}
results=[]
for r in hud:
    if r['display_name']!='Tank' or r['panel']!='1':continue
    slot=slots[key(r)]
    row=campaign[slot][0]
    pr, mult=row['enemyPowerRating'],row['difficultyMultiplier']
    res=[int(r[x]) for x in ('energy_resistance','heat_resistance','physical_resistance')]
    element=(3,2,1)[res.index(max(res))]
    a,b=chains[element]
    raw=[by[a,pr][x]+by[b,pr][x] for x in ('HPBase','energyBase','heatBase')]
    obs=[int(r[x]) for x in ('max_hp','max_energy','max_heat')]
    normal=[math.floor(mult*x+.5) for x in raw]
    low=max((y-.5)/x for x,y in zip(raw,obs)); high=min((y+.5)/x for x,y in zip(raw,obs))
    assert low < high, (key(r), raw, obs)
    results.append((key(r),obs,normal,low,high))
assert len(results)==58 and sum(o==n for _,o,n,_,_ in results)==41
print('PASS: all 76 map references and 284 visible HUD panels; 41/58 tank tuples exact to captured Normal candidate; other 17 each fit a uniform multiplier at captured PR. No runtime change or selected-difficulty claim.')
