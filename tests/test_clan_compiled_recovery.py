"""Recovered independent native bytecode layout check, not execution."""
import runpy,sys
m=runpy.run_path('tests/test_daily_quests_native.py')
g=m['g'];parse=m['parse_with_static']
for tag,_,data in g.read_swf(sys.argv[1])[2]:
    if tag!=82:continue
    a=data[data.index(b'\0',4)+1:]; names,classes,bodies=parse(a)
    if 'LocalClanRewards' not in classes:continue
    assert 'LocalArenaMatch' in classes
    def body(cls,method):
        start,_,_=bodies[classes[cls][method][1]];r=g.Reader(a,start);r.many(4);size=r.u();return a[r.p:r.p+size]
    def positions(code,name,argc):
        ids=[i for i,v in names.items() if v[2]==name]; assert ids,name
        return sorted([j for i in ids for op in [0x46,0x4f] for j in range(len(code)) if code.startswith(bytes([op])+g.enc(i)+bytes([argc]),j)])
    finish=body('LocalArenaMatch','finishState')
    backup=positions(finish,'backup',1); settle=positions(finish,'settle',6); stage=positions(finish,'stageWin',3); restore=positions(finish,'restore',2)
    assert len(backup)==3 and len(settle)==len(stage)==len(restore)==1 and backup[0]<settle[0]<stage[0]<backup[1]<backup[2]<restore[0],(backup,settle,stage,restore)
    claim=body('LocalClanRewards','claim')
    mark=positions(claim,'mark',4);persist=positions(claim,'saveGuestData',1);rollback=positions(claim,'restore',2);flush=positions(claim,'flush',0)
    assert len(mark)==1 and len(persist)==2 and len(rollback)==1 and len(flush)>=2
    assert mark[0]<persist[0]<flush[0]<rollback[0]<persist[1]<flush[-1],(mark,persist,flush,rollback)
    strs=g.string_ids(a)
    for name in ['Clan fuel box','Rare Power Unit','10 Tokens','20,000 Gold','50 Tokens','Clan Premium Box','100 Tokens']:
        assert name in strs,name
    print('Recovered compiled Clan backup/ranked settlement/stage/rollback and claim mark/save/rollback order PASS; no AVM execution')
    break
else:raise AssertionError('missing clan class')
