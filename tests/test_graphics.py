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
# LAB adaptive HIGH: exact native graphics inputs and all non-target methods.
for owner,methods in [
    ('BMDataManager',['createInventoryTileListItem2Sub','createInventoryTileListItem','createItem_basedOnPlayerItemID','itemGrpLoaded','createItemTileListItem']),
    ('BMItem',['convertMeIntoBitmap','createAssetsBitmap']),
    ('BMMechView',['initLoadItemGrp','itemGrpDoneLoading']),
]:
    for method in methods:verify(owner,method,[])
assert patched[1][cls+20][2]=='localColoredBitmap' and patched[1][cls+21][2]=='localColorQuality'
old,rest=code(original,'BMDataManager','colorItemGrp');actual,new_rest=code(patched,'BMDataManager','colorItemGrp')
_,_,h=original[3][original[2]['BMDataManager']['colorItemGrp'][1]]
_,_,nh=patched[3][patched[2]['BMDataManager']['colorItemGrp'][1]]
assert nh[1]==h[1]+1 and nh[2:]==h[2:] and rest==new_rest==b'\x00'
helper=h[1];get=b'\x62'+game.enc(helper);prefix=b'\x60'+game.enc(cls)+b'\x63'+game.enc(helper)
stage=bytes.fromhex('60de0966ab19');expected=old
medium=bytes.fromhex('60de0966ab1960b1a50166fea90161b0a501');low=bytes.fromhex('60de0966ab192ca8c00261b0a501')
for native,flag in ((medium,b'\x26'),(low,b'\x27')):
    replacement=get+stage+flag+b'\x4f'+game.enc(cls+21)+b'\x02'
    assert expected.count(native)==1;expected=expected.replace(native,game.pad(replacement,len(native)))
native=bytes.fromhex('2a630ed14f90960101d15d2a620e2cac8b01264a2a036191aa01')
replacement=b'\x63\x0e\xd1'+get+b'\xd1\x62\x0e\x62\x04\xd3\xd2\x46'+game.enc(cls+20)+b'\x05'+bytes.fromhex('6191aa01')
assert expected.count(native)==1;expected=expected.replace(native,game.pad(replacement,len(native)))
assert actual==expected[:2]+prefix+expected[2:]
# No original branch/switch may enter prologue before the cached helper local.
for i in range(len(old)-3):
    if 0x0c<=old[i]<=0x1a:assert i+4+int.from_bytes(old[i+1:i+4],'little',signed=True) not in (0,1)
    if old[i]==0x1b:
        try:
            r=game.Reader(old,i+4);count=r.u()
            if count>len(old):continue
            offsets=[old[i+1:i+4]]+[old[r.p+j*3:r.p+(j+1)*3] for j in range(count+1) if r.p+(j+1)*3<=len(old)]
            assert all(i+int.from_bytes(v,'little',signed=True) not in (0,1) for v in offsets)
        except (IndexError,ValueError):pass
old,rest=code(original,'BMMechView','buildItems');actual,new_rest=code(patched,'BMMechView','buildItems')
def dispatch(op):return b'\x60'+game.enc(cls)+b'\x24'+bytes([op])+b'\xd0\x4f'+game.enc(cls+2)+b'\x02'
assert actual==old[:2]+dispatch(48)+old[2:-1]+dispatch(49)+b'\x47' and rest==new_rest
old,rest=code(original,'BMItem','initialize');actual,new_rest=code(patched,'BMItem','initialize')
icon=b'\x60'+game.enc(cls)+b'\x24\x32\x62\x04\xd2\xd3\x4f'+game.enc(cls+2)+b'\x04'
assert actual==old[:-1]+icon+b'\x47' and rest==new_rest
helper_source=Path('scripts/MechGraphics.as').read_text()
helper=helper_source
wrapper=Path('scripts/fix_admin_ui.py').read_text()
assert 'drawWithQuality(part,new Matrix(dx,0,0,dy)' in helper_source and 'result.width=w;result.height=h;' in helper_source
assert 'original.draw(part);result=new Bitmap(original,"auto",true)' in helper_source
assert 'Math.ceil(Math.max(1,d)*4)/4' in helper_source and 'visitPart' not in helper_source
print('Adaptive HIGH: exact native art tags, unchanged non-target graphics methods, same-size quality/draw hooks, native transform/animation semantics retained.')

# Visual preference persistence preserves native setter and original values.
old_pref,rest=code(original,'BMScreenProfileOptions','refreshGameSettings')
actual_pref,new_rest=code(patched,'BMScreenProfileOptions','refreshGameSettings')
pref=b'\x60'+game.enc(cls)+b'\x24\x1d\xd1\x4f'+game.enc(cls+2)+b'\x02'
assert actual_pref==old_pref[:-1]+pref+old_pref[-1:] and rest==new_rest
assert 'savePreference(key:String)' in helper and 'applyPreferences(gameData)' in wrapper

# LAB renderer override: native screen lifecycle entry only, unchanged code.
for m,op in [('addScreen',56),('removeScreen',57)]:
    old,rest=code(original,'BMScreensManager',m);actual,new_rest=code(patched,'BMScreensManager',m)
    prefix=b'\x60'+game.enc(cls)+bytes([0x24,op,0xd1])+b'\x4f'+game.enc(cls+2)+b'\x02'
    assert actual==old[:2]+prefix+old[2:] and rest==new_rest==b'\x00'
print('Renderer: native add/remove screen entry guards, exact original methods preserved.')

# Production build has no per-frame instrumentation: native animation methods exact.
for owner,method in [('BMMechView','onEnterFrameTrigger'),('BMScreenBattle','onEnterFrameTrigger'),('BMDataManager','colorMovieClip')]:
    verify(owner,method,[])
assert 'MechGraphics.profile' not in wrapper and 'Event.ENTER_FRAME' not in helper_source and 'getTimer' not in helper_source
assert '" • assets "' in helper_source and '" • render "' in helper_source
assert 'if(rendererOverride){restoreRenderer();return;}' in helper_source
assert 'if(diag.text!=info)' in Path('scripts/AdminErrors.as').read_text() and 'stack.length-1' in wrapper
assert 'FLAT_CLASSES' not in helper_source and 'battleRootOff' not in helper_source
print('Clean renderer: native frame handlers untouched, no lab telemetry, guarded stable ADMIN updates and selected quality persistence.')
