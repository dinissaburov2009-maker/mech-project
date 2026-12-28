"""Recorded synthetic Android normal and independently recompiled Tier4 R14 checks."""
import base64,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('qa').resolve()));from read_raid_lab_sol import parse
p=json.loads(Path('qa/raid-r14-crossbuild-runtime-fixtures.json').read_text())
assert p['sourceCommit']=='c728920c25035f0b51126a2db206cce56e80a254'
assert p['normalSWFSHA256']=='077fff0a9853dc82549f119f7456fc05f7e89fbfec7b627e446ad1421783169d'
assert p['tier4SWFSHA256']=='97eb44e40914450388bd4bdb308b21184d3d0315a6490c7a3877bc7bb1e8a86b'
files={}
for name,row in p['files'].items():
    b=base64.b64decode(row['sol_base64'],validate=True)
    assert len(b)==row['size'] and hashlib.sha256(b).hexdigest()==row['sha256']
    files[name]=parse(b)
def delta(a,b):
    return {k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
before=files['r14-normal-pre.sol'];start=files['r14-normal-battle.sol'];win=files['r14-normal-fight2.sol'];home=files['r14-normal-return.sol'];cold=files['r14-normal-cold.sol']
for row in [start,win,home,cold]:
    assert row['items']==before['items'] and len(row['items'])==28
    assert row['mechLocalRaidMapPractice']==before['mechLocalRaidMapPractice']
    assert delta(row['profile'],before['profile']) <= {'lastBattleCreditAddon'}
    assert (row['profile']['gold'],row['profile']['tokens'],row['profile']['XP'],row['profile']['level'],row['profile']['battleCredits'])==(146256,0,254015,27,60)
    assert len([k for k in row['profile'] if k.startswith('mapProgress')])==9
assert before['mechLocalRaidMapPractice']['last']['outcome']=='win' and before['mechLocalRaidMapPractice']['pending'] is None
a=before['mechLocalArena'];b=start['mechLocalArena'];c=win['mechLocalArena']
assert a['pending']==[] and a['sequence']==2 and b['sequence']==b['pending']==3
assert c['sequence']==3 and c['pending']==0 and delta(b,a)=={'sequence','pending'}
assert delta(c,a)=={'sequence','pending','raidPracticeHistory'}
assert len(c['raidPracticeHistory'])==1 and {k:v for k,v in c['raidPracticeHistory'][0].items() if k!='at'}=={'id':3,'raidID':467,'mech':1,'result':'win'}
assert c==home['mechLocalArena']==cold['mechLocalArena']
assert delta(before,start)=={'profile','mechLocalArena'} and delta(before,win)=={'profile','mechLocalArena'}
assert delta(win,home) <= {'profile','mechBoxState','mechBaseSnapshot'}
assert delta(home,cold) <= {'profile','mechBoxState','mechBaseSnapshot'}
print('PASS R14 normal isolated native victory/Continue/hangar/cold, only normal practice history and passive timestamps, prior map terminal exact.')
seed=files['seed-467-final-clear.sol'];load=files['r14-rebuild467-cold.sol'];result=files['r14-rebuild467-terminal.sol'];end=files['r14-rebuild467-home.sol']
assert p['files']['seed-467-final-clear.sol']['sha256']=='b4e83b2a911151f9ae4c5d92b1fcd65f669cf9627c94e9b5da663166b2fc6d84'
assert seed['mechLocalRaidMapPractice']==load['mechLocalRaidMapPractice']
s=load['mechLocalRaidMapPractice']['pending']
assert s['progress']==[24,26,6,2,4] and s['position']==3 and s['stats'][0]['hp']==1178
assert s['startPairs']==[[2,2,7],[4,4,5],[6,2,7],[24,4,5],[26,2,7]]
for row in [load,result,end]:
    assert row['profile']==seed['profile'] and row['items']==seed['items'] and len(row['items'])==28
    assert row['mechLocalArena']==seed['mechLocalArena']
    assert (row['profile']['gold'],row['profile']['tokens'],row['profile']['XP'],row['profile']['level'],row['profile']['battleCredits'])==(595616,1,1796570,56,57)
assert delta(seed,load) <= {'mechBaseSnapshot','mechBoxState'}
assert delta(load,result)=={'mechLocalRaidMapPractice'}
assert result['mechLocalRaidMapPractice']==end['mechLocalRaidMapPractice']=={'version':1,'sequence':2,'pending':None,'last':{'id':2,'outcome':'win','mapKey':s['ticket']['mapKey']}}
assert delta(result,end) <= {'mechBaseSnapshot','mechBoxState'}
print('PASS current independently compiled Tier4 R14 restores actual recorded all-five checkpoint to native zero-score terminal, no replay/reward or other save changes.')
