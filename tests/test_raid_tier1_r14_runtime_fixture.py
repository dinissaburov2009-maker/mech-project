"""Recorded synthetic Android R14 Tier1 regression, not a fresh game run."""
import base64,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('qa').resolve()));from read_raid_lab_sol import parse
p=json.loads(Path('qa/raid468-r14-runtime-fixtures.json').read_text())
assert p['sourceCommit']=='c728920c25035f0b51126a2db206cce56e80a254'
assert p['labSWFSHA256']=='d1694ac80ef759bac84c05d44110482647132bcf2429ea9d3bbef21e891bd9bb'
files={}
for name,row in p['files'].items():
    b=base64.b64decode(row['sol_base64'],validate=True)
    assert len(b)==row['size'] and hashlib.sha256(b).hexdigest()==row['sha256']
    files[name]=parse(b)
seed=files['seed-r10-partial.sol'];login=files['r14-cold-home1.sol'];before=files['r14-pre-resume.sol']
assert p['files']['seed-r10-partial.sol']['sha256']=='104d5f3bfcc0a088641345723e45aba0129efd62bcd4af2d1f6bbbe4d4606988'
assert seed['profile']==login['profile'] and seed['items']==login['items']
assert seed['mechLocalRaidMapPractice']==login['mechLocalRaidMapPractice']==before['mechLocalRaidMapPractice']
assert set(k for k in seed.keys()|login.keys() if seed.get(k)!=login.get(k))=={'mechLocalArena','mechBaseSnapshot','mechBoxState'}
assert {k for k in seed['mechLocalArena'].keys()|login['mechLocalArena'].keys() if seed['mechLocalArena'].get(k)!=login['mechLocalArena'].get(k)}=={'coinDay'}
assert set(k for k in login.keys()|before.keys() if login.get(k)!=before.get(k))=={'mechDailyLogin','profile'}
assert {k for k in login['profile'].keys()|before['profile'].keys() if login['profile'].get(k)!=before['profile'].get(k)}=={'gold','lastBattleCreditAddon'}
assert before['profile']['gold']-login['profile']['gold']==6000 # separately claimed synthetic calendar-day bonus, NOT Raid
assert before==files['r14-resumed-map.sol']==files['r14-boss-attempt.sol']==files['r14-tier1-result.sol']
s=before['mechLocalRaidMapPractice']['pending']
assert s['progress']==[18,15] and s['position']==14 and s['stats'][0]['hp']==888
assert s['startPairs']==[[15,1,8],[18,2,7]] and s['color']==301
assert p['observedBoss']=={'HP':253,'energy':86,'heat':61}
checkpoint=files['r14-tier1-victory.sol'];result=files['r14-tier1-terminal.sol'];home=files['r14-tier1-win-home.sol'];cold=files['r14-tier1-cold-win.sol']
for row in [checkpoint,result,home,cold]:
    assert row['profile']==before['profile'] and row['items']==before['items'] and row['mechLocalArena']==before['mechLocalArena']
    assert len(row['items'])==28 and row['profile']['playerName']=='Guest'
    assert len([k for k in row['profile'] if k.startswith('mapProgress')])==9
    assert row['profile']['missionID']==0 and row['profile']['mission_layout']==''
    assert (row['profile']['gold'],row['profile']['tokens'],row['profile']['XP'],row['profile']['level'],row['profile']['battleCredits'])==(146256,0,254015,27,60)
t=checkpoint['mechLocalRaidMapPractice']['pending']
assert t['ticket']==s['ticket'] and t['equipment']==s['equipment']
assert t['progress']==[18,15,1] and t['position']==2 and t['stats'][0]['hp']==885
assert t['startPairs']==[[1,3,6],[15,1,8],[18,2,7]]
assert set(k for k in before.keys()|checkpoint.keys() if before.get(k)!=checkpoint.get(k))=={'mechLocalRaidMapPractice'}
assert set(k for k in checkpoint.keys()|result.keys() if checkpoint.get(k)!=result.get(k))=={'mechLocalRaidMapPractice'}
assert result['mechLocalRaidMapPractice']==home['mechLocalRaidMapPractice']==cold['mechLocalRaidMapPractice']=={'version':1,'sequence':2,'pending':None,'last':{'id':2,'outcome':'win','mapKey':s['ticket']['mapKey']}}
assert set(k for k in result.keys()|home.keys() if result.get(k)!=home.get(k)) <= {'mechBoxState','mechBaseSnapshot'}
assert set(k for k in home.keys()|cold.keys() if home.get(k)!=cold.get(k)) <= {'mechBoxState','mechBaseSnapshot'}
print('PASS recorded R14 current Tier1 native regression: original R10 two-fight save resumes, actual boss (not stomp) cleared, exact all-three checkpoint/terminal, exit and cold preserved, zero Raid reward. Prior separate synthetic day4 bonus only.')
