import runpy,sys,json
from pathlib import Path
m=runpy.run_path('tests/test_daily_quests_native.py');g=m['g'];parse=m['parse_with_static']
chunks=[]
for tag,_,data in g.read_swf(sys.argv[1])[2]:
    if tag!=82:continue
    a=data[data.index(b'\0',4)+1:]; names,classes,bodies=parse(a);chunks.append((a,names,classes,bodies))
for cls in ['LocalDailyQuests','LocalClanRewards','LocalArenaAchievements','OfflineTitanTickets','LocalTitanTicketLedger','LocalTitanTicketBridge']:
    assert sum(cls in c for a,n,c,b in chunks)==1,cls
a,n,c,b=next(x for x in chunks if 'LocalTitanTicketBridge' in x[2])
rows=json.loads(Path('data/original_titan_tickets.json').read_text())['rows']
assert sum(len(v) for r in rows.values() for v in r.values())==1584
assert sum(x>0 for r in rows.values() for v in r.values() for x in v)==228
assert not any(x for v in rows['2'].values() for x in v)
assert any(s.startswith('{') and json.loads(s)==rows for s in g.string_ids(a) if s.startswith('{"0":{') and s.endswith('}}'))
def code(cls,method):
    start,_,_=b[c[cls][method][1]];r=g.Reader(a,start);r.many(4);size=r.u();return a[r.p:r.p+size]
def call_positions(body,name,argc):
    ids=[i for i,v in n.items() if v[2]==name]; assert ids,name
    return sorted(j for i in ids for op in [0x46,0x4f] for j in range(len(body)) if body.startswith(bytes([op])+g.enc(i)+bytes([argc]),j))
def one(body,name,argc):
    p=call_positions(body,name,argc);assert len(p)==1,(name,p);return p[0]
one(code('MechAdmin','campaignValue'),'preview',4)
record=code('MechAdmin','recordLocalCampaign')
assert one(record,'prepareSoloMap',1)<one(record,'prepare',1)<one(record,'record',1)<one(record,'beginCreated',1)
save=code('MechAdmin','localBase');titan=one(save,'beforeNativeSave',1)
assert any(i<titan for i in call_positions(save,'save',1));assert one(save,'remember',1)<titan
loot=code('LocalCampaignLoot','stage')
assert one(loot,'stageWin',3)<one(loot,'refillForEarnedXP',3)<one(loot,'stage',3)
one(code('LocalCampaignLoot','beforeCompletion'),'clearMark',0)
for cls,method in [('MechAdmin','quests'),('LocalArenaMatch','finishState'),('LocalClanRewards','claim'),('LocalDailyQuests','claimDaily')]:
    body=code(cls,method)
    for name,argc in [('beginCreated',1),('stageWin',3),('beforeNativeSave',1)]:
        if cls=='LocalArenaMatch' and name=='stageWin':continue
        assert not call_positions(body,name,argc),(cls,method,name)
print('Combined six exact helper class copies and scoped compiled Titan call ordering/isolation and all 1,584 exact rows PASS')
