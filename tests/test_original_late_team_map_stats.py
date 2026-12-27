"""Corroborate proposed visual team tank subtype; no server roster claim."""
import hashlib,json,sys,zlib,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
from offline_catalog import decode,SOURCE
from offline_vehicles import CHAINS,power_rating
from campaign_map_observations import layouts

ev=json.loads(Path('data/original_campaign_map_crosschecks.json').read_text())
payload=SOURCE.read_bytes()
assert hashlib.sha256(payload).hexdigest()==ev['captured_vehicle_catalog']['payload_sha256']
assert hashlib.sha1(b'blob '+str(len(payload)).encode()+b'\0'+payload).hexdigest()==ev['captured_vehicle_catalog']['blob_sha']
chains={n:CHAINS[f'tank:{n}'] for n in (1,2,3)}
assert {str(k):list(v) for k,v in chains.items()}==ev['captured_vehicle_catalog']['tank_chains']
records=decode(zlib.decompress(payload))
by={(r['chainID'],power_rating(r)):r for r in records if r['chainID'] in sum((tuple(x) for x in chains.values()),())}
with zipfile.ZipFile('reports/capture.zip') as archive:
 capture=json.loads(archive.read('original_capture_clean.json'))['initial']['general']['campaignMissionsData']
for story,slot,expected in [(1,81,(1490,524,524)),(3,6,(966,334,334))]:
 row=capture[str(story)][str(slot)][2];pr=row['enemyPowerRating'];d=row['difficultyMultiplier'];assert d==2.0
 vals={}
 for typ,(a,b) in chains.items():
  p,q=by[a,pr],by[b,pr]
  vals[typ]=tuple(int(d*(p[k]+q[k])) for k in ('HPBase','energyBase','heatBase'))
 assert vals[1]==expected and vals[2]!=expected and vals[3]!=expected
 assert {str(k):dict(zip(('HP','E','H'),v)) for k,v in vals.items()}==ev['captured_vehicle_catalog'][f'PR{pr}']
reg=layouts()
for candidate in ev['mode2_team_boss_candidates']:
 assert candidate['mode']==2
 for loc in candidate['locations']:
  k=f"{loc['story']}:{loc['chapter']}:{loc['path']}:{loc['mission']}";assert reg[k]['mode']==2 and reg[k]['layout']==candidate['proposed_layout']
print('Two original visible T1 HUD tuples match exact captured vehicle body/leg stats; four candidate maps mode-scoped, not server exact.')
