"""Recorded synthetic Android repeat Tier1 evidence, not a fresh run."""
import json
from pathlib import Path
x=json.loads(Path('qa/raid-v111-native-report-fresh-evidence.json').read_text())
assert x['source_commit']=='38a7cc6514eb89581874d94d63d7a1cff04782a6'
assert x['game_swf_sha256']=='266f8316d6e8d0d29a7b29414098df0b5d1ebf3dfc205a1554a9475e78e36fc4'
s=x['snapshots']; b=s['report-fresh-start']; old=b['last']; assert old['id']==1
assert b['pending']['ticket']['id']==2 and b['pending']['evidence']['events']==[]
for n,r in s.items():
    for k in ('profile_sha256','items_sha256','arena_sha256','item_count','wallet'):
        assert r[k]==b[k],(n,k)
    assert set(r['changed_root_vs_start'])<={'mechLocalRaidMapPractice','mechBaseSnapshot','mechBoxState'}
assert s['report-fresh-home']['last']==old and s['report-fresh-menu']['last']==old
assert s['report-fresh-first']['last']==old
v=s['report-fresh-victory']; q=v['last']; assert v['pending'] is None and q['id']==2 and q['outcome']=='win'
e=q['evidence']; assert not e['partial'] and e['initialClears']==[] and e['origin']==[[941,941]] and e['current']==[[885,941]]
assert len(e['events'])==3
for row,(cell,before,after,own,enemy) in zip(e['events'],[(18,941,941,0,0),(15,941,888,53,0),(1,888,885,0,3)]):
    assert row['added']==[cell] and row['before']==[[before,941]] and row['after']==[[after,941]]
    r=row['report']; z=r['summary']; assert r['cell']==cell and r['result']=='youWon' and z['completeActionStream'] and z['team']==1
    a=z['hpAttribution']; assert a['start']==before and a['end']==after and a['ownActionLoss']==own and a['opponentActionLoss']==enemy
for n in ('report-fresh-continue','report-fresh-home-return'):
    assert s[n]['pending'] is None and s[n]['last']==q and s[n]['sequence']==2
print('PASS fresh native repeat Tier1: 3 original reports, HP941->885, new ticket only once, full victory and return, no profile/item/Arena changes.')
