"""Read-only source visual OD8 subtype/count regression; not original exact map."""
import hashlib,json,sys,zlib,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
from offline_catalog import decode,SOURCE
from offline_vehicles import CHAINS,power_rating
from campaign_map_observations import layouts

ev=json.loads(Path('data/original_od8_insane_evidence.json').read_text()); payload=SOURCE.read_bytes()
assert hashlib.sha1(b'blob '+str(len(payload)).encode()+b'\0'+payload).hexdigest()==ev['captured_tanks']['source_blob_sha']
ids={a for e in (1,2,3) for a in CHAINS[f'tank:{e}']}
by={(r['chainID'],power_rating(r)):r for r in decode(zlib.decompress(payload)) if r['chainID'] in ids}
with zipfile.ZipFile('reports/capture.zip') as archive:
 capture=json.loads(archive.read('original_capture_clean.json'))['initial']['general']['campaignMissionsData']
row=capture['0']['81'][2];assert (row['enemyPowerRating'],row['difficultyMultiplier'])==(49,2.0)
vals={}
for e in (1,2,3):
 a,b=CHAINS[f'tank:{e}'];p,q=by[a,49],by[b,49];vals[str(e)]={k:2*(p[f]+q[f]) for k,f in [('HP','HPBase'),('E','energyBase'),('H','heatBase')]}
assert vals==ev['captured_tanks']['expected_hud_by_element'];assert vals['2']==ev['captured_tanks']['observed_tank_hud'] and vals['1']!=vals['2'] and vals['3']!=vals['2']
v=layouts()['0:7:main:8'];assert (v['rows'],v['columns'],v['startLocation'],v['mode'])==(7,9,59,2) and v['layout']==ev['proposed_layout']
groups={x[0]:list(map(int,x[1:])) for x in (g.split('_') for g in v['layout'].split('|'))}
assert len(groups['M2'])==4 and len(groups['T2'])==2 and len(groups['B1'])==1 and not any(k.startswith('J') for k in groups)
assert len(groups['L3'])==4 and len(groups['L2'])==4 and len(groups['L1'])==1 and sum(int(k[1])*len(groups[k]) for k in ('L1','L2','L3'))==21
assert ev['static_validation']['all_required_reachable'] and ev['od6_separate_count_element_evidence']['location']['slot']==79
team=Path('scripts/LocalCampaignTeam.as').read_text();assert 'if(loc.displayNumber==6&&mode==2)' in team and 'M2_3_6_7' in team
print('OD8 original Insane two heat tank HUDs match captured T2; four heat mechs, physical boss, 21 pickups; OD6 geometry unchanged.')
