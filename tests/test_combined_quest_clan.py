"""Merged source and compiled AVM2 instruction/metadata regression; no runtime claim."""
import pathlib,sys,runpy,json,zipfile
p=pathlib.Path
daily=runpy.run_path('tests/test_daily_quests_native.py')
g=daily['g']; parser=daily['parse_with_static']; q=daily['quest_rows']
with zipfile.ZipFile('reports/capture.zip') as archive:
    original=json.loads(archive.read('original_capture_clean.json'))['initial']['questsData']
original["6"]=json.loads(p("original_server_data.json").read_text(encoding="utf-8-sig"))["questsData"]["6"]
assert len(q)==86 and all(row==original[k] for k,row in q.items())
assert set(q).issubset(original)
assert {'2','4','5','4001','4002','4003','1040','1041','1042'} <= set(q)
assert sum(1 for v in q.values() if v['subType']=='ladderWins')==7
source=p('scripts/fix_admin.py').read_text()
assert 'ladderWins:LocalDailyQuests.arenaWins(guestRoot.mechLocalArena,day)' in source
assert 'rule.type==2&&rule.subType=="ladderWins" ? lifetimeArenaWins' in source
arena=p('scripts/LocalArenaMatch.as').read_text()
assert 'LocalClanRewards' in arena
assert 'LocalDailyQuests.recordRankedWin' in p('scripts/LocalArena.as').read_text()
compiled=[]
for tag,_,data in g.read_swf(sys.argv[1])[2]:
    if tag!=82:continue
    a=data[data.index(b'\0',4)+1:]; names,classes,bodies=parser(a)
    compiled.append((a,names,classes,bodies))
for cls in ['LocalDailyQuests','LocalClanRewards','LocalArenaAchievements']:
    assert sum(cls in c for a,n,c,b in compiled)==1,cls
for a,n,c,b in compiled:
    if 'MechAdmin' in c and 'quests' in c['MechAdmin']:
        start,_,_=b[c['MechAdmin']['quests'][1]];r=g.Reader(a,start);r.many(4);size=r.u();body=a[r.p:r.p+size]
        for name,count in [('arenaWins',1),('rankedWins',2),('syncPaid',1),('presentPrepaidQuest',3),('claimDaily',1)]:
            indices=[i for i,v in n.items() if v[2]==name]
            assert indices, name
            # AVM2 callproperty/callpropvoid with one-byte argc.
            actual=sum(body.count(bytes([op])+g.enc(i)+bytes([argc])) for i in indices for op in [0x46,0x4f] for argc in range(8))
            assert actual==count,(name,actual,count)
        break
else:raise AssertionError('missing MechAdmin.quests')
checks=0
for d in range(4):
    for lifetime in [0,1,2,3,4,5,49,50,99,100,999,1000,1234]:
        for row in q.values():
            if row['subType']!='ladderWins':continue
            val=lifetime if row['type']==2 else d
            expected={2:d>=3,4001:lifetime>=1,4002:lifetime>=3,4003:lifetime>=5,1040:lifetime>=50,1041:lifetime>=100,1042:lifetime>=1000}
            assert (val>=row['requiredProgress'])==expected[row['questID']]
            checks+=1
assert checks==364
print('Combined 86 exact captured quests, separate counters, 364 domain model cases, exact class copies and compiled call counts PASS')
