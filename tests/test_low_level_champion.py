"""Cross-level/clock/duplicate tests of the exact captured low-level Champion row.
Python model and compiled SWF access only, not Android execution.
"""
import json,sys,zipfile,itertools,runpy
from pathlib import Path
x=runpy.run_path("tests/test_daily_quests_native.py")
q=x["quest_rows"]
assert q["6"]==json.loads(Path("original_server_data.json").read_text(encoding="utf-8-sig"))["questsData"]["6"]
assert q["5"]['minLevel']==8 and q["6"]['maxLevel']==7
assert q["5"]['requiredProgress']==4 and q["6"]['requiredProgress']==3
assert q["5"]['reward']['tokens']==q["6"]['reward']['tokens']==10
s=Path("scripts/fix_admin.py").read_text(); module=Path("scripts/LocalDailyQuests.as").read_text()
assert 'for each(var dailyID:int in [1,2,3,4,5,6])' in s
assert 'd.paid[5]=true; d.paid[6]=true;' in s
assert 'if((id==5||id==6)&&d.paid[id])amount=rule.requiredProgress;' in s
assert 'championClaims(guestRoot,day,int(profile.level))' in s
assert 'return level>=8?5:6;' in module and 'for each(var id:int in [1,3,4])' in module
assert 'check(id==championID(int(p.level)), "Champion level gate");' in module
assert 'check(!marks.hasOwnProperty(String(sibling))||Number(marks[sibling])<day&&Number(marks[sibling])!=-1' in module
assert 'check(championClaims(root,day,int(p.level))==(id==5?4:3)' in module
assert module.index('marks[id]=day;root.mechQuestClaims=marks;')<module.index('persist(dm,"daily quest reward");')
assert 'p.tokens_bonus+=amount;' in module
def slot(level):return 5 if level>=8 else 6
def needed(level):return (1,2,3,4) if level>=8 else (1,3,4)
def progress(level,day,marks):return sum(marks.get(k)==day for k in needed(level))
def claimed(day,marks):return any(marks.get(i)==day for i in (5,6))
def canclaim(id,level,day,marks):
    return id==slot(level) and all(k not in marks or marks[k]<day and marks[k]!=-1 for k in (5,6)) and progress(level,day,marks)==len(needed(level))
day=20815; total=0
for level in range(1,12):
    visible=[int(k) for k,v in q.items() if v['type']==1 and (v['minLevel']<0 or level>=v['minLevel']) and (v['maxLevel']<0 or level<=v['maxLevel'])]
    assert set(visible)==set(needed(level))|{slot(level)}
    for seq in itertools.permutations(needed(level)):
        marks={k:day-1 for k in [1,2,3,4,5,6]}; marks[4001]=-1
        for n,i in enumerate(seq):
            assert not canclaim(slot(level),level,day,marks)
            marks[i]=day
            assert progress(level,day,marks)==n+1
            total+=2
        assert canclaim(slot(level),level,day,marks)
        assert not canclaim(11-slot(level),level,day,marks)
        marks[slot(level)]=day
        for next_level in (1,7,8,101):
            assert claimed(day,marks) and not canclaim(slot(next_level),next_level,day,marks)
            assert not claimed(day+1,marks)
            rollover=dict(marks)
            for k in needed(next_level):rollover[k]=day+1
            assert canclaim(slot(next_level),next_level,day+1,rollover)
            assert not canclaim(slot(next_level),next_level,day-1,rollover)
            total+=4
        assert marks[4001]==-1
        total+=3
# prior sibling permanent/future/malformed marker blocks instead of awarding twice
for level in (1,7,8,101):
    for bad in (-1,day,day+1):
        m={k:day for k in needed(level)};m[11-slot(level)]=bad
        assert not canclaim(slot(level),level,day,m)
        total+=1
print("Low-level Champion exact row6, row5 counterpart, one reward per UTC day incl level 7→8, immediate refresh, compiled table. Model assertions",total,"No Android execution.")
