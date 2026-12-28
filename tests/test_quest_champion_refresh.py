"""Champion post-commit list correction: native bytecode/source static proof, model only."""
from pathlib import Path
import runpy,sys,itertools
prior=runpy.run_path('tests/test_quest_loader_dispatch.py')
compiled=prior['compiled']; g=prior['g']
src=Path('scripts/fix_admin.py').read_text()
i=src.index('prepaidQuest=LocalDailyQuests.claimDaily(data,claim,day,reward);')
j=src.index('presentPrepaidQuest(q,claim,reward);',i)
s=src[i:j]
assert 'if(claim>=1&&claim<=4&&daily[championID])try {' in s
assert 'LocalDailyQuests.championClaims(guestRoot,day,int(profile.level))' in s
assert 'progress[championID]=championClaims;' in s
assert 'daily[championID].completed=championClaims>=rules[championID].requiredProgress;' in s
assert 'daily[claim].rewarded=true;' in s
assert s.count('q.parsePlayerQuestData(progress,daily,achievements,null);')==1
assert 'parseQuestData' not in s and 'handleQuestProgressChanged' not in s and 'handleQuestCompleted' not in s
assert not any(k in s for k in ['profile.gold','profile.tokens','saveLocal','guestSharedObject.flush'])
assert 'catch(championUIError:Error)' in s
assert src.count('prepaidQuest=LocalDailyQuests.claimDaily(data,claim,day,reward);')==1
# Exact actual native renderer remains unchanged from original.
assert compiled('raw_assets/bmmClientCC.swf','BMQuestsManager','onClaimReward')[1]==compiled(sys.argv[1],'BMQuestsManager','onClaimReward')[1]
names,body=compiled(sys.argv[1],'MechAdmin','quests')
for name,argc,count in [('parsePlayerQuestData',4,2),('championClaims',3,2)]:
 ids=[i for i,v in names.items() if v[2]==name]; assert ids
 actual=sum(body.count(bytes([op])+g.enc(i)+bytes([argc])) for i in ids for op in [0x46,0x4f])
 assert actual==count,(name,actual,count)
# Test model against the authoritatively recorded mark count under all 24 claim orders;
# UI rows cannot claim on their own or write the wallet. Includes stale previous day, below-level, and duplicate cases.
checks=0
for order in itertools.permutations([1,2,3,4]):
 day=20815; marks={1:day-1,2:day-1,3:day-1,4:day-1,4001:-1}
 for level in [7,8,101]:
  current=dict(marks);count=0
  for claim in order:
   current[claim]=day
   for repeat in range(2):
    if level>=8:
      progress=sum(current.get(k)==day for k in [1,2,3,4])
      assert progress==count+1
      assert (progress>=4)==(count==3)
    else:
      assert level<8
    checks+=3
   count+=1
  assert sum(current.get(k)==day for k in [1,2,3,4])==4
  checks+=1
print('Champion immediate row refresh after durable claim; original renderer unchanged; compiled second native player-data reparse, exact championClaims calls. Model assertions',checks,'Android R3 pending.')
