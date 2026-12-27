"""Read recorded R11 synthetic Android map start; not a new game run."""
import base64,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('qa').resolve()));from read_raid_lab_sol import parse
r=json.loads(Path('qa/raid467-r11-runtime-fixtures.json').read_text());assert r['sourceFixtureSHA256']=='52450822df27fc8f6d19cd083e8c35a45cf44795c15b257d8791f43544b97804'
assert r['r11LabSWFSHA256']=='4197c8fede5df477132afeffd5b9f0523e90b34b7cc9270a99b89073d07ce96b'
d={}
for n,row in r['files'].items():
 b=base64.b64decode(row['sol_base64'],validate=True);assert len(b)==row['size'] and hashlib.sha256(b).hexdigest()==row['sha256'];d[n]=parse(b)
a,b=d['r11-before-map.sol'],d['r11-map.sol'];assert set(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k))=={'mechLocalRaidMapPractice'}
assert a['profile']==b['profile'] and a['items']==b['items'] and a['mechLocalArena']==b['mechLocalArena'];assert len(a['items'])==81
p=a['profile'];assert (p['playerName'],p['missionID'],p['currentStoryID'],p['gold'],p['tokens'],p['XP'],p['level'],p['battleCredits'])==('Guest',0,1,595616,1,1796570,56,57)
q=b['mechLocalRaidMapPractice'];assert q['sequence']==1 and q['last'] is None
s=q['pending'];assert s['raidID']==467 and s['team']==2 and s['ticket']['tier']==3 and s['position']==39 and s['color']==302 and s['progress']==[]
assert [(x['hp'],x['energy'],x['heat']) for x in s['stats']]==[(1328,114,85),(970,76,120)]
print('PASS recorded R11 native Android Tier4 2v2 map start; exact team stats and independent pending record, all raw profile, 81 items and Arena unchanged. Evidence replay only.')
