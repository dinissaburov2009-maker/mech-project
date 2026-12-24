"""Verify actual APK SWF native quality option patch and original renderer."""
import struct
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as game

path = sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf'


def inspect(path):
    tags = game.read_swf(path)[2]
    all_classes=set()
    client=None
    sizers=set()
    for tag,_,data in tags:
        if tag==39:
            sprite=struct.unpack_from('<H',data)[0]
            if sprite in (1809,3717):
                assert all(name in data for name in (b'mcSizer_btnQualityMinus',b'mcSizer_btnQualityPlus',b'txtQualityTitle',b'txtQualityLevel'))
                sizers.add(sprite)
        if tag!=82: continue
        abc=data[data.index(b'\0',4)+1:]
        names,classes,bodies=game.parse(abc)
        all_classes.update(classes)
        if 'BMDataManager' in classes:
            assert client is None
            client=(abc,names,classes,bodies)
    assert client and sizers=={1809,3717}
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

def verify(owner,method,changes):
    old,rest=code(original,owner,method)
    expected=old
    for pos,before,after in changes:
        assert len(before)==len(after) and expected[pos:pos+len(before)]==before
        expected=expected[:pos]+after+expected[pos+len(before):]
    actual,new_rest=code(patched,owner,method)
    assert actual==expected and rest==new_rest, (owner,method)

# Do not force HIGH/default or change mech loading, bitmap matrices, animation
# or color drawing. Only remove the permanent stage quality reset.
for owner,method in [('BMClient','addedToStage'),('BMDataManager','colorItemGrp'),
                     ('BMMechView','initLoadItemGrp'),('BMMechView','itemGrpDoneLoading')]:
    verify(owner,method,[])
low=b'\x60'+game.enc(1246)+b'\x66'+game.enc(3243)+b'\x60'+game.enc(21169)+b'\x66'+game.enc(21170)+b'\x61'+game.enc(21168)
old,_=code(original,'BMExternalAssetsManager','finalizeAsset')
assert old.count(low)==2
verify('BMExternalAssetsManager','finalizeAsset',[(old.rindex(low),low,b'\x02'*len(low))])

# Existing native UI sizers exist. Restore creation, callbacks, direct
# click event registration and truthfully displayed values only for +/-.
mobile=bytes.fromhex('60852b66da34')
false=bytes.fromhex('270202020202')
cls,=[i for i,v in patched[1].items() if v[2]=='MechAdmin']
assert patched[1][cls+2][2]=='localBase'
save=b'\x60'+game.enc(cls)+b'\x24\x11\xd0\x4f'+game.enc(cls+2)+b'\x02'
strings=game.string_ids(original[0])
for screen,positions,locals_ in [
    ('BMScreenProfileOptions',(82,593,631,668),(7,8)),
    ('BMScreenBattleOptions',(68,588,629,666),(6,7)),
]:
    changes=[(pos,mobile,false) for pos in positions]
    for pos,local in zip((548,553),locals_):
        changes.append((pos,bytes([0x20,0x80,0x08,0x63,local]),b'\x02'*5))
    verify(screen,'refreshScreen',changes)
    verify(screen,'refreshButtons',[(2,mobile,false)])
    changes=[(5,mobile,false)]
    if screen=='BMScreenProfileOptions':
        for pos,level in [(58,'medium'),(76,'low')]:
            changes.append((pos,b'\x2c'+game.enc(strings['high']),b'\x2c'+game.enc(strings[level])))
        verify(screen,'languageUpdate',[(362,mobile,false)])
    verify(screen,'refreshQualityText',changes)
    for method in ('qualityMinusClicked','qualityPlusClicked'):
        old,rest=code(original,screen,method)
        actual,new_rest=code(patched,screen,method)
        assert old.endswith(b'\x47') and actual==old[:-1]+save+old[-1:] and new_rest==rest
helper=Path('scripts/MechGraphics.as').read_text()
assert 'cacheAsBitmap' not in helper and 'Matrix' not in helper
assert 'MechGraphics.title' not in Path('scripts/AdminUI.as').read_text()
print('Native quality SWF checks passed: original sizers, 2 screens, 4 click handlers, persistence, original mech rendering retained.')
