"""Check real compiled campaign values, not a second hand-written table."""
import json,sys,zipfile,re
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as game
with zipfile.ZipFile('reports/capture.zip') as z:
    initial=json.loads(z.read('original_capture_clean.json'))['initial']
original=initial['general']['campaignMissionsData']
sys.path.insert(0,str(Path('scripts').resolve()))
from campaign_event_capture import validated
changed,extra_bosses,event_disputes=validated(initial)
reference=json.loads(Path('original_server_data.json').read_text(encoding='utf-8-sig'))['campaignMissionsData']
map_src=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
calls=re.findall(r'this\.(createWorldMap\w+LocationData)\((.*?)\);',map_src)
core_slots={str(i) for i,(name,_) in enumerate(calls) if name=='createWorldMapMissionLocationData'}
assert len(core_slots)==76
compiled=None; native=None
for tag,_,data in game.read_swf(sys.argv[1] if len(sys.argv)>1 else game.OUT_SWF)[2]:
    if tag!=82: continue
    abc=data[data.index(b'\0',4)+1:]
    names,classes,bodies=game.parse(abc)
    if game.R in classes: native=(abc,names,classes,bodies)
    if 'MechAdmin' in classes:
        for s in game.string_ids(abc):
            if s.startswith('{"0":{') and len(s)>10000:
                x=json.loads(s)
                if set(x)=={'0','1','3'}: compiled=x
assert compiled is not None and native is not None
assert sum(len(v)*3 for v in compiled.values())==1461
for story,locations in compiled.items():
    assert locations.keys()==(original[story].keys()|({'10297'} if story=='0' else set()))
    for loc,variants in locations.items():
        for mode,row in enumerate(variants):
            if story=='0' and loc=='10297':
                orig=changed[loc][mode]
                assert row==[orig['battleCreditsCost'],orig['min']['gold'],orig['max']['gold'],orig['min']['xp'],orig['firstClearRewardTokens'],orig['enemyPowerRating'],orig['difficultyMultiplier'],0]
                continue
            orig=original[story][loc][mode]; other=reference[story][loc][mode]
            if (story,loc,mode) in event_disputes or orig!=other:
                assert row[1]==row[2]==orig['min']['gold']
            else:
                assert row[1:3]==[orig['min']['gold'],orig['max']['gold']]
            assert orig['enemyPowerRating']==other['enemyPowerRating']
            assert orig['difficultyMultiplier']==other['difficultyMultiplier']
            assert row[5:7]==[orig['enemyPowerRating'],orig['difficultyMultiplier']],(story,loc,mode,row)
            assert row[7]==int(loc in core_slots and bool(orig['max']['boxes'])),(story,loc,mode,row)
            assert row[6]>0
assert compiled['0']['10118'][1][6]==1.6 and compiled['0']['10118'][2][6]==2.2
abc,names,classes,bodies=native
def method(name):
    r=game.Reader(abc,bodies[classes[game.R][name][1]][0]);n=r.many(5)[-1];return abc[r.p:r.p+n]
for name,field in [('getMissionEnemyPowerRating',6),('getMissionDifficultyMultiplier',7)]:
    r=game.Reader(method(name));assert r.byte()==0xd0 and r.byte()==0x30
    assert r.byte()==0x60 and names[r.u()][2]=='MechAdmin'
    assert r.byte()==0x25 and r.u()==field
    assert r.byte()==0xd1 and r.byte()==0xd2 and r.byte()==0xd3
    assert r.byte()==0x46 and names[r.u()][2]=='campaignValue' and r.u()==4
    assert r.byte()==0x48
reward_header=game.Reader(abc,bodies[classes[game.R]['getMissionRewards'][1]][0]).many(5)
assert reward_header[0]>=16, 'RewardRange with item boxes requires expanded operand stack'
reward_method=method('getMissionRewards');admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
assert b'\x60'+game.enc(admin)+b'\x25'+game.enc(8)+b'\xd1\xd2\xd3' in reward_method
assert b'\x2c'+game.enc(game.string_ids(abc)['boxes']) in reward_method
assert 'campaignValue(field:int, story:int=-1, location:int=-1, mode:int=0):Number' in Path('scripts/fix_admin.py').read_text()
print('All 1461 compiled campaign power/difficulty rows and native lookup dispatch passed.')
