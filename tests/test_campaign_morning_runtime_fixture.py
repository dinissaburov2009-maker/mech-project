"""Recorded synthetic Android campaign map/XP-crossing evidence, not a new game run."""
import base64,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('qa').resolve()));from read_raid_lab_sol import parse
p=json.loads(Path('qa/campaign-morning-runtime-fixtures.json').read_text())
assert p['sourceSWFSHA256']=='cecf8a7010280c5dea793183866b007d50eaef5e9209ea2b83acf5869a5ef2ea'
f={}
for n,row in p['files'].items():
    b=base64.b64decode(row['sol_base64'],validate=True)
    assert len(b)==row['size'] and hashlib.sha256(b).hexdigest()==row['sha256']
    f[n]=parse(b)
def profile(n):return f[n]['profile']
seed=f['seed-xp-cross.sol'];before=f['morning-baseline.sol'];a=before['profile']
assert seed['profile']['playerName']=='Guest' and len(seed['items'])==28
assert seed['profile']['XP']==264399 and seed['profile']['level']==27
assert a['gold']==146256 and a['tokens']==0 and a['XP']==264399 and a['battleCredits']==60
assert before['items']==seed['items'] and a['gold']-seed['profile']['gold']==6000 # separately claimed daily
layout='CA1_13_16|SI2_5_8|L1_1_4|M1_2|SI1_9_12|J1_14|XX_17_20|T1_3'
names=['morning-dl3-map.sol','morning-dl3-after-buggy.sol','morning-dl3-paused.sol','morning-cold-home.sol','morning-cold-map.sol','morning-dl3-mid.sol']
for n in names:
    b=profile(n);assert b['gold']==a['gold'] and b['XP']==a['XP'] and b['tokens']==a['tokens']
    assert b['mission_layout']==layout and b['missionID']==3 and b['currentMissionSlot']==2 and b['currentStoryID']==0
    assert b['battleCredits']==58 and f[n]['items']==before['items'] and f[n]['mechLocalArena']==before['mechLocalArena']
assert (profile(names[1])['mission_progress'],profile(names[1])['mission_gold'],profile(names[1])['mission_xp'])==([14],40,10)
for n in names[2:5]:
    b=profile(n);assert (b['mission_progress'],b['mission_gold'],b['mission_xp'],b['mission_playerPosition'])==([14,13,9,5],90,10,6)
    assert b['mission_hp']==879
b=profile(names[-1]);assert b['mission_gold']==950 and b['mission_xp']==455
assert sorted(b['mission_progress'])==sorted([14,13,9,5,8,4,12,16,1])
won=f['morning-dl3-victory.sol'];b=won['profile']
assert (b['gold']-a['gold'],b['XP']-a['XP'],b['tokens']-a['tokens'],b['level'],b['battleCredits'])==(1100,500,0,28,58)
assert b['mission_gold']==0 and b['mission_xp']==0
assert sorted(b['mission_progress'])==sorted([14,13,9,5,8,4,12,16,1,2,3])
assert b['missionsCompleted']==a['missionsCompleted']+1
assert all(b[k]==a[k] for k in a if k.startswith('mapProgress'))
assert won['items']==before['items'] and won['mechLocalArena']==before['mechLocalArena']
popup=f['morning-level28-popup.sol'];b=popup['profile']
assert b['missionID']==0 and b['mission_layout']=='' and b['gold']==147356 and b['XP']==264899 and b['tokens']==0
assert popup['mechLevelRewards']=={'v':1,'high':28,'pending':[{'level':28,'card':29516}]}
claimed=f['morning-level28-credited.sol'];b=claimed['profile']
assert (b['gold'],b['tokens'],b['XP'],b['level'],b['battleCredits'])==(164856,2,264899,28,58)
assert claimed['mechLevelRewards']=={'v':1,'high':28,'pending':[]}
assert len(claimed['items'])==29 and claimed['items'][:28]==before['items'] and claimed['items'][28]['itemID']==29516
assert claimed['mechLocalArena']==before['mechLocalArena']
print('PASS recorded actual DL3 40G/10XP first battle, 25G each structure, cold resume, all required cells, 1100G/500XP payout, Lv27→28, exact 2T/17500G and one Epic card on level claim. No duplicate core payout.')
