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
c=d['r11-team-stable.sol'];assert set(k for k in a.keys()|c.keys() if a.get(k)!=c.get(k))=={'mechLocalRaidMapPractice'}
assert a['profile']==c['profile'] and a['items']==c['items'] and a['mechLocalArena']==c['mechLocalArena']
r=c['mechLocalRaidMapPractice'];assert r['sequence']==1 and r['last'] is None
s=r['pending'];assert s['team']==2 and s['ticket']['tier']==3 and s['position']==31 and s['color']==302 and s['progress']==[24] and s['activeMech']==2
assert [(x['hp'],x['hpMax'],x['energy'],x['heat']) for x in s['stats']]==[(1328,1328,114,85),(76,970,76,120)] and s['startPairs']==[[24,4,5]]
assert all(x['missionOriginValuesCreated'] is True for x in s['stats'])
cold=d['r11-cold-team-map.sol'];assert cold['profile']==c['profile'] and cold['items']==c['items'] and cold['mechLocalArena']==c['mechLocalArena'] and cold['mechLocalRaidMapPractice']==c['mechLocalRaidMapPractice']
assert set(k for k in c.keys()|cold.keys() if c.get(k)!=cold.get(k))=={'mechBoxState','mechBaseSnapshot'}
print('PASS recorded R11 native Android Tier4 2v2 map start, actual completed first tank squad and cold restore; exact two HP rows/active checkpoint/position, all raw profile, 81 items and Arena unchanged. Evidence replay only.')

second=d['r11-team-two-squads.sol'];assert second['profile']==c['profile'] and second['items']==c['items'] and second['mechLocalArena']==c['mechLocalArena']
assert set(k for k in c.keys()|second.keys() if c.get(k)!=second.get(k))=={'mechLocalRaidMapPractice','mechBoxState','mechBaseSnapshot'}
r=second['mechLocalRaidMapPractice'];s=r['pending'];assert r['sequence']==1 and r['last'] is None
assert s['progress']==[24,26] and s['position']==33 and s['activeMech']==1 and s['startPairs']==[[24,4,5],[26,2,7]]
assert [(x['hp'],x['hpMax']) for x in s['stats']]==[(1047,1328),(76,970)]
print('PASS recorded second native Tier4 2v2 enemy squad, preserved actual synthetic profile and checkpoint; evidence replay only.')

loss=d['r11-team-loss.sol'];home=d['r11-team-loss-home.sol']
assert loss['profile']==c['profile'] and loss['items']==c['items'] and loss['mechLocalArena']==c['mechLocalArena']
assert set(k for k in c.keys()|loss.keys() if c.get(k)!=loss.get(k))=={'mechLocalRaidMapPractice','mechBoxState','mechBaseSnapshot'}
r=loss['mechLocalRaidMapPractice'];assert r['pending'] is None and r['sequence']==1 and r['last']=={'id':1,'mapKey':s['ticket']['mapKey'],'outcome':'loss'}
assert set(k for k in home.keys()|loss.keys() if home.get(k)!=loss.get(k))=={'mechBoxState'}
print('PASS recorded actual R11 Tier4 team defeat and Continue/home; terminal loss, no pending, exact inventory/profile/Arena, no rewards. Evidence replay only.')
