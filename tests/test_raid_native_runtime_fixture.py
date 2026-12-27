"""Read recorded *synthetic* Android SOL snapshots; not a new game run."""
import base64,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('qa').resolve()));from read_raid_lab_sol import parse
p=json.loads(Path('qa/raid468-r10-runtime-fixtures.json').read_text())
assert p['sourceFixtureSHA256']=='894208d5ff0bf66947d1b243bc7108f383683f1e4544fc644781e3699ad62b19'
assert p['r8LabSWFSHA256']=='3cc99761500e74896409de1229a195cebef59bda6fa277e50fcab457aec6b119'
assert p['r10LabSWFSHA256']=='065c961f6625d6a638a40cb767cba5757707aa340833ed7863669ea99aaac12c'
files={}
for name,row in p['files'].items():
    b=base64.b64decode(row['sol_base64'],validate=True)
    assert len(b)==row['size'] and hashlib.sha256(b).hexdigest()==row['sha256']
    files[name]=parse(b)
a=files['r8-before-map.sol'];b=files['r8-boss2.sol'];c=files['r10-partial-stable.sol']
for row in files.values():
    assert row['profile']==a['profile'] and row['items']==a['items'] and row['mechLocalArena']==a['mechLocalArena']
    assert row['profile']['playerName']=='Guest' and row['profile']['missionID']==0 and row['profile']['mission_layout']==''
    assert len(row['items'])==28
    assert (row['profile']['gold'],row['profile']['tokens'],row['profile']['XP'],row['profile']['level'],row['profile']['battleCredits'])==(140256,0,254015,27,60)
    assert len([k for k in row['profile'] if k.startswith('mapProgress')])==9
assert set(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k))=={'mechLocalRaidMapPractice'}
assert 'mechLocalRaidMapPractice' not in a
mapKey='468:0:1:1:X1_8_9_11_12|B3_1|J1_18|M1_15|XX_21_22_24_25'
r=b['mechLocalRaidMapPractice'];assert r=={'version':1,'sequence':1,'pending':None,'last':{'id':1,'outcome':'win','mapKey':mapKey}}
r=c['mechLocalRaidMapPractice'];assert r['sequence']==2 and r['last']==b['mechLocalRaidMapPractice']['last']
s=r['pending'];assert s['ticket']=={'id':2,'missionID':1000000002,'week':0,'day':1,'tier':0,'mapKey':mapKey}
assert s['position']==14 and s['progress']==[18,15] and s['color']==301 and s['activeMech']==1
assert s['startPairs']==[[15,1,8],[18,2,7]]
assert (s['stats'][0]['hp'],s['stats'][0]['hpMax'],s['stats'][0]['energy'],s['stats'][0]['heat'])==(888,941,143,122)
assert s['stats'][0]['missionOriginValuesCreated'] is True
cold=files['r10-cold-partial-map.sol'];abort=files['r10-abort-result.sol'];home=files['r10-abort-home.sol']
assert cold['mechLocalRaidMapPractice']==c['mechLocalRaidMapPractice']
assert abort['mechLocalRaidMapPractice']==home['mechLocalRaidMapPractice']=={'version':1,'sequence':2,'pending':None,'last':{'id':2,'outcome':'abort','mapKey':mapKey}}
assert set(k for k in c.keys()|cold.keys() if c.get(k)!=cold.get(k))=={'mechBoxState'}
assert set(k for k in cold.keys()|abort.keys() if cold.get(k)!=abort.get(k))=={'mechLocalRaidMapPractice'}
assert set(k for k in abort.keys()|home.keys() if abort.get(k)!=home.get(k))=={'mechBoxState'}
print('PASS recorded synthetic Android SOLs: R8 full-map zero-score terminal, R10 two-fight stable HP/cell checkpoint, actual cold resume and abort/Continue/hangar. Exact inventory, profile, nine progress maps and Arena unchanged; normal box clock only. Evidence replay only.')
