"""Cross-check original 2v2 guide tank HUDs with the captured catalog.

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

maps = read('original_2v2_video_map_index.csv')
hud = read('original_2v2_video_hud.csv')
assert len(maps) == len({key(r) for r in maps}) == 76
assert all(r['label_verified'] == '1' for r in maps)
assert Counter(int(r['chapter']) for r in maps) == dict(enumerate((7,11,10,11,11,16,10),1))
assert len(hud) == 276 and {key(r) for r in hud} == {key(r) for r in maps}
assert all(r['difficulty'] == 'not_shown' for r in maps+hud)
assert len({(r['source_seconds'],r['panel']) for r in hud}) == 276
triples={key(r) for r in hud if r['panel_count']=='3'}
assert not triples
assert sum(r['panel_count']=='2' for r in hud)==274
assert {key(r) for r in hud if r['panel_count']=='1'}=={('5','side','3'),('7','main','6')}
pair_rows=read('original_team_video_map_pairs.csv')
other=read('original_3v3_video_map_index.csv')
assert len(pair_rows)==len(other)==76
assert {key(r) for r in pair_rows}=={key(r) for r in maps}=={key(r) for r in other}
assert all(r['visual_geometry']=='same_visible_object_and_group_positions' for r in pair_rows)
assert sum(r['prior_2v2_candidate']=='1' or r['prior_3v3_candidate']=='1' for r in pair_rows)==40
for pair in pair_rows:
    k=key(pair)
    left=next(r for r in maps if key(r)==k)
    right=next(r for r in other if key(r)==k)
    assert (pair['source_2v2'],pair['seconds_2v2'])==(left['source'],left['source_seconds'])
    assert (pair['source_3v3'],pair['seconds_3v3'])==(right['source'],right['source_seconds'])
slots = {key(r): r['location'] for r in read('campaign_core_balance_review.csv') if r['story']=='1'}
with zipfile.ZipFile(ROOT / 'reports/capture.zip') as archive:
    campaign=json.loads(archive.read('original_capture_clean.json'))['initial']['general']['campaignMissionsData']['1']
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
assert len(results)==58 and sum(o==n for _,o,n,_,_ in results)==17
print('PASS: all 76 map references and 276 visible HUD panels; 17/58 tank tuples exact to captured Normal candidate; other 41 each fit a uniform multiplier at captured PR. No runtime change or selected-difficulty claim.')
