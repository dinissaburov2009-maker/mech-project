"""Verify 2024 original Insane boss HUD evidence and independent PR diagnostic."""
import csv, json, math, sys, zipfile, zlib
from collections import defaultdict, Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from offline_catalog import decode, SOURCE
from offline_vehicles import power_rating, TIER_OFFSETS

def read(name):
    with (ROOT/'data'/name).open(newline='') as f:
        return list(csv.DictReader(f))

obs=read('original_21_bosses_insane_hud.csv')
comparison=read('original_21_bosses_insane_comparison.csv')
maps=read('original_1v1_insane_boss_board_index.csv')
assert len(obs)==len(comparison)==21
assert Counter(int(d['story']) for d in obs)=={0:7,1:7,3:7}
assert len({(d['story'],d['chapter']) for d in obs})==21
assert all(d['difficulty']=='Insane' and d['frame_state'] in {'entry','fresh_next_member'} for d in obs)
assert len(maps)==7 and [r['frame_state'] for r in maps].count('pre_action_entry')==6
with zipfile.ZipFile(ROOT/'reports/capture.zip') as archive:
    capture=json.loads(archive.read('original_capture_clean.json'))['initial']
items={r['itemID']:r for r in decode(zlib.decompress(SOURCE.read_bytes()))}
chains=defaultdict(dict)
for record in items.values():
    if record['specialStatus'] in TIER_OFFSETS:
        chains[record['chainID']][power_rating(record)]=record

def candidate(name,pr,mult):
    sums=[0,0,0]
    for slot,item in capture['missionBossData'][name].items():
        if slot not in ('torso','leg') and not slot.startswith('module'): continue
        row=items[item]; chain=chains[row['chainID']]
        row=chain.get(pr) or chain[min(chain) if power_rating(row)>pr else max(chain)]
        sums=[a+row[k] for a,k in zip(sums,('HPBase','energyBase','heatBase'))]
    return tuple(math.floor(a*mult+0.5) for a in sums)
plus2_exact=[];no_offset_exact=[]
for d,c in zip(obs,comparison):
    name=d['display_name'];story=d['story'];chapter=int(d['chapter'])
    slot=(6,18,29,41,53,70,81)[chapter-1]
    row=capture['general']['campaignMissionsData'][story][str(slot)][2]
    pr=row['enemyPowerRating'];mult=row['difficultyMultiplier']
    assert (c['story'],c['chapter'],c['display_name'],int(c['slot']),int(c['captured_pr']),float(c['captured_multiplier']))==(story,d['chapter'],name,slot,pr,mult)
    actual=tuple(int(d[k]) for k in ('max_hp','max_energy','max_heat'))
    expected=tuple(int(c['observed_'+stat]) for stat in ('hp','energy','heat'))
    assert expected==actual
    for offset,label in [(2,'plus2'),(0,'no_offset')]:
        modeled=candidate(name,pr+offset,mult)
        assert tuple(int(c['candidate_'+label+'_'+stat]) for stat in ('hp','energy','heat'))==modeled
        exact=modeled==actual
        assert int(c[label+'_exact'])==exact
        if exact:(plus2_exact if offset else no_offset_exact).append(name)
assert plus2_exact==[]
assert len(no_offset_exact)==13
assert {r['display_name'] for r in obs if r['story']=='3'}<=set(no_offset_exact)
print('PASS: 21 Insane boss HUDs, 7 solo boss boards; raw PR+2 model matches 0/21, no-offset 13/21. No runtime change.')
