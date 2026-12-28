"""Private combined source and native compiled dispatch isolation review."""
from pathlib import Path
import runpy,sys,ast,json
m=runpy.run_path('tests/test_daily_quests_native.py')
g=m['g'];parse=m['parse_with_static'];chunks=[]
for tag,_,data in g.read_swf(sys.argv[1])[2]:
    if tag!=82:continue
    a=data[data.index(b'\0',4)+1:]; names,classes,bodies=parse(a);chunks.append((a,names,classes,bodies))
def code(cls,method):
    a,n,c,b=next(x for x in chunks if cls in x[2] and method in x[2][cls])
    start,_,_=b[c[cls][method][1]];r=g.Reader(a,start);r.many(4);size=r.u()
    return n,a[r.p:r.p+size]
def positions(cls,method,name,argc):
    n,z=code(cls,method);ids=[i for i,v in n.items() if v[2]==name];assert ids,name
    return sorted(j for i in ids for op in [0x46,0x4f] for j in range(len(z)) if z.startswith(bytes([op])+g.enc(i)+bytes([argc]),j))
def one(cls,method,name,argc):
    p=positions(cls,method,name,argc);assert len(p)==1,(cls,method,name,p);return p[0]
for cls in ['LocalDailyQuests','LocalClanRewards','LocalArenaAchievements','OfflineTitanTickets','LocalTitanTicketLedger','LocalTitanTicketBridge','LocalRaidMapSession','LocalRaidMapPilot','LocalRaidMapPlan','LocalRaidResumeDraft','LocalRaidNativeDraft','OfflineRaid468']:
    assert sum(cls in c for a,n,c,b in chunks)==1,cls
# Stable R11 constant prefix and appended two Daily names; use actual compiled game QName order.
n,z=code('BMDataManager','saveGuestData')
ids=[i for i,v in n.items() if v[2]=='MechAdmin'];assert len(ids)==1
names=['localRaidPracticeSkipAnalytics','localRaidMapSaveGuard','localRaidMapActive','localRaidMapTeam','localRaidMapBossLegacy','localRaidMapWin','localDailyFusion','bindQuestReward']
ordered=[next(i for i,v in n.items() if v[2]==s) for s in names]
assert ordered==list(range(ordered[0],ordered[0]+len(names)))
# Prefix guard precedes any ordinary native profile writes, returns directly if
# owned; op74 is a separate tail that the guarded branch cannot reach.
guard=one('BMDataManager','saveGuestData','localRaidMapSaveGuard',2)
assert z[guard+len(b'\x46'+g.enc(ordered[1])+b'\x02'):guard+len(b'\x46'+g.enc(ordered[1])+b'\x02')+5]==g.jump(1,0x12)+b'\x47'
pfx=one('MechAdmin','localRaidMapSaveGuard','beforeNativeSave',2)
one('MechAdmin','localBase','beforeNativeSave',1)
assert one('MechAdmin','finishArenaLocal','battleResult',4)<one('MechAdmin','finishArenaLocal','finishLocally',2)
assert one('MechAdmin','tryCampaignOpponent','opponent',3)<one('MechAdmin','tryCampaignOpponent','wantsOpponent',3)
# Source-level checks of the state domains; direct Raid commits never mutate
# Clan/Arena/Titan, nor can a Raid map earn on Clan/Titan ordinary paths.
session=Path('scripts/LocalRaidMapSession.as').read_text();bridge=Path('scripts/LocalTitanTicketBridge.as').read_text()
assert 'comm' in session
assert 'LocalClanRewards' not in session and 'LocalTitanTicketBridge' not in session and 'LocalArena.settle' not in session
assert '!dm.raidData.isRaidInProgress()' in bridge and '!LocalArenaMatch.active' in bridge and '[0,1,3].indexOf(story)<0' in bridge
panel=Path('flex/admin/LocalRaidPanel.as').read_text()
assert panel.count('MAP_PILOT:Boolean=false;')==panel.count('MAP_PILOT_TIER4:Boolean=false;')==1
clan=Path('scripts/LocalArenaMatch.as').read_text()
assert 'if(ranked&&!transitionPractice)' in clan and 'if(won&&!raidPractice&&state.history.length)LocalClanRewards.stageWin' in clan
assert one('LocalArenaMatch','finishState','stageWin',3)<one('LocalArenaMatch','finishState','saveGuestData',1) if len(positions('LocalArenaMatch','finishState','saveGuestData',1))==1 else min(positions('LocalArenaMatch','finishState','saveGuestData',1))>one('LocalArenaMatch','finishState','stageWin',3)
print('PASS 12 helper classes, R11 constant-prefix order, Raid pre-write short circuit vs Titan op74, opponent/result precedence, rank-only Clan stage, practice reward isolation, both LAB flags OFF')
