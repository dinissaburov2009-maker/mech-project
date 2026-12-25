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
# All non-bytecode tags, including shapes, sprites, layouts and original
# art, are preserved byte-for-byte; only ABC methods may change.
def non_abc(path):
    return [(kind,data) for kind,_,data in game.read_swf(path)[2] if kind not in (72,82)]
assert non_abc('raw_assets/bmmClientCC.swf')==non_abc(path)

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
for owner,method in [('BMMechView','initLoadItemGrp'),('BMMechView','itemGrpDoneLoading')]:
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
startup=bytes.fromhex('60de0966ab1960b1a50166b2a50161b0a501')
early=b'\x60'+game.enc(cls)+b'\x24\x15\xd0\x4f'+game.enc(cls+2)+b'\x02'
old,rest=code(original,'BMClient','addedToStage')
actual,new_rest=code(patched,'BMClient','addedToStage')
assert old.count(startup)==1 and actual==old.replace(startup,startup+early) and rest==new_rest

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
# Original native graphic methods, including all mobile bitmap generation,
# color flags, smoothing and cache transforms, are identical to the client.
for owner,methods in [
    ('BMDataManager',['colorItemGrp','createInventoryTileListItem2Sub','createInventoryTileListItem','createItem_basedOnPlayerItemID','itemGrpLoaded','createItemTileListItem']),
    ('BMItem',['initialize','convertMeIntoBitmap','createAssetsBitmap']),
    ('BMMechView',['buildItems','initLoadItemGrp','itemGrpDoneLoading']),
]:
    for method in methods:
        verify(owner,method,[])
helper=Path('scripts/MechGraphics.as').read_text()
wrapper=Path('scripts/fix_admin_ui.py').read_text()
for term in ['drawWithQuality','cacheAsBitmapMatrix','prepareMech','prepareIcon','refineColoredIcon','smoothIcon']:
    assert term not in helper
for term in ['MechGraphics.prepareMech','MechGraphics.prepareIcon','MechGraphics.refineColoredIcon','MechGraphics.smoothIcon']:
    assert term not in wrapper
assert 'MechGraphics.title' not in Path('scripts/AdminUI.as').read_text()
print('Native art, all 12 rendering/color/bitmap methods and all original cache settings are unchanged; only native quality persistence remains.')

# Visual preference persistence preserves native setter and original values.
old_pref,rest=code(original,'BMScreenProfileOptions','refreshGameSettings')
actual_pref,new_rest=code(patched,'BMScreenProfileOptions','refreshGameSettings')
pref=b'\x60'+game.enc(cls)+b'\x24\x1d\xd1\x4f'+game.enc(cls+2)+b'\x02'
assert actual_pref==old_pref[:-1]+pref+old_pref[-1:] and rest==new_rest
assert 'savePreference(key:String)' in helper and 'applyPreferences(gameData)' in wrapper
