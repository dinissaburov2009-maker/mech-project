"""Verify actual APK SWF graphics patches, not the decompiled source."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as game

path = sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf'


def inspect(path):
    tags = game.read_swf(path)[2]
    all_classes=set()
    client=None
    for tag,_,data in tags:
        if tag!=82: continue
        abc=data[data.index(b'\0',4)+1:]
        names,classes,bodies=game.parse(abc)
        all_classes.update(classes)
        if 'BMDataManager' in classes:
            assert client is None
            client=(abc,names,classes,bodies)
    assert client
    return client,all_classes


def code(client,owner,method):
    abc,names,classes,bodies=client
    start,end,header=bodies[classes[owner][method][1]]
    r=game.Reader(abc,start);r.many(4);n=r.u()
    return abc[r.p:r.p+n],abc[r.p+n:end]


original,_=inspect('raw_assets/bmmClientCC.swf')
patched,classes=inspect(path)
assert {'MechAdmin','MechGraphics','OfflineCatalog'} <= classes
assert 'OldItems' not in classes
stage_set=b'\x60'+game.enc(1246)+b'\x66'+game.enc(3243)
qual_set=b'\x60'+game.enc(21169)+b'\x66'
quality=b'\x61'+game.enc(21168)
low=stage_set+qual_set+game.enc(21170)+quality
high=stage_set+qual_set+game.enc(22997)+quality
medium=stage_set+qual_set+game.enc(21758)+quality
low_string=stage_set+b'\x2c'+game.enc(game.string_ids(original[0])['low'])+quality
for owner,method,patterns in [
    ('BMClient','addedToStage',[(low,high,1)]),
    ('BMExternalAssetsManager','finalizeAsset',[(low,b'\x02'*len(low),2)]),
    ('BMDataManager','colorItemGrp',[(medium,b'\x02'*len(medium),1),(low_string,b'\x02'*len(low_string),1)]),
]:
    old,rest=code(original,owner,method)
    expected=old
    for before,after,count in patterns:
        assert expected.count(before)==count
        expected=expected.replace(before,after)
    actual,new_rest=code(patched,owner,method)
    assert actual==expected and rest==new_rest, (owner,method)
# The native loading methods are otherwise untouched. Both actual part paths
# dispatch op17 with the MovieClip argument, before the original instructions.
cls,=[i for i,v in patched[1].items() if v[2]=='MechAdmin']
assert patched[1][cls+2][2]=='localBase'
for method,param in [('initLoadItemGrp',0xd2),('itemGrpDoneLoading',0xd1)]:
    old,rest=code(original,'BMMechView',method)
    hook=b'\x60'+game.enc(cls)+b'\x24\x11'+bytes([param])+b'\x4f'+game.enc(cls+2)+b'\x02'
    actual,new_rest=code(patched,'BMMechView',method)
    assert actual==old[:2]+hook+old[2:] and rest==new_rest
print('Graphics SWF checks passed: HIGH default, 4 quality assignments, 2 mech-loading hooks, original bodies retained.')
