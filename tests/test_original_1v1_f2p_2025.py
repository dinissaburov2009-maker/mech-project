"""Cross-check owner-provided 2025 F2P original video, without changing runtime."""
import csv, json, math, sys, zipfile, zlib
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from offline_catalog import decode, SOURCE
from offline_vehicles import power_rating, TIER_OFFSETS

def read(name):
    with (ROOT/'data'/name).open(newline='') as f:
        return list(csv.DictReader(f))

observed=read('original_1v1_f2p_2025_hud.csv')
assert len(observed)==4
assert [(r['display_name'],int(r['max_hp'])) for r in observed]==[
    ('RAMBOY',190),('EXTERMINATOR',191),('CYBER GOAT',250),('MOLOTOV',358)]
maps=read('original_1v1_f2p_2025_map_crosschecks.csv')
assert len(maps)==3 and all(m['team_map_match']=='no' for m in maps)
known=read('campaign_map_observations.csv')
for m in maps[:2]:
    r=next(r for r in known if all(r[x]==m[x] for x in ('story','chapter','path','mission')))
    assert all(r[x]==m[x] for x in ('rows','columns','start'))
    assert r['layout']==m['geometry_candidate']
assert maps[2]['geometry_candidate'] in (ROOT/'scripts/LocalCampaignTeam.as').read_text()
assert all(m['difficulty']=='Normal_first_clear' for m in maps+observed)
with zipfile.ZipFile(ROOT/'reports/capture.zip') as z:
    capture=json.loads(z.read('original_capture_clean.json'))['initial']
items={r['itemID']:r for r in decode(zlib.decompress(SOURCE.read_bytes()))}
chains=defaultdict(dict)
for record in items.values():
    if record['specialStatus'] in TIER_OFFSETS:
        chains[record['chainID']][power_rating(record)]=record

def candidate(name, pr, multiplier):
    total=[0,0,0]
    for slot,item in capture['missionBossData'][name].items():
        if slot not in ('torso','leg') and not slot.startswith('module'): continue
        row=items[item]; chain=chains[row['chainID']]
        row=chain.get(pr) or chain[min(chain) if power_rating(row)>pr else max(chain)]
        total=[a+row[k] for a,k in zip(total,('HPBase','energyBase','heatBase'))]
    return tuple(math.floor(a*multiplier+0.5) for a in total)

with_offset=[];without_offset=[]
for r,slot in zip(observed,(6,18,29,41)):
    mission=capture['general']['campaignMissionsData']['0'][str(slot)][0]
    name=r['display_name']; pr=mission['enemyPowerRating']; mult=mission['difficultyMultiplier']
    actual=tuple(int(r[k]) for k in ('max_hp','max_energy','max_heat'))
    with_offset.append(candidate(name,pr+2,mult))
    without_offset.append(candidate(name,pr,mult)==actual)
assert with_offset==[(154,53,38),(152,67,39),(263,46,46),(367,94,99)]
assert without_offset==[False,False,True,True]
print('PASS: 4 original first-clear boss HUDs, 3 independent 1v1 map checks; no runtime stats changes asserted.')
