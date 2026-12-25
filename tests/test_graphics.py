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
# Only the true (UI high-quality) branch retains the actual stage setting.
# The false/default LOW branch called by the original full mech is unchanged.
medium=b'\x60'+game.enc(1246)+b'\x66'+game.enc(3243)+b'\x60'+game.enc(21169)+b'\x66'+game.enc(21758)+b'\x61'+game.enc(21168)
old,_=code(original,'BMDataManager','colorItemGrp')
assert old.count(medium)==1
native_cache=bytes.fromhex('d1d16691aa014f91960101d12cd6b9025d8198014a819801006193a901d12661b1a301')
assert old.count(native_cache)==1
expected=old.replace(medium,b'\x02'*len(medium))
at=expected.index(native_cache)
refine=b'\x60'+game.enc(cls)+b'\x24\x14\xd1\xd3\x4f'+game.enc(cls+2)+b'\x03'
tail=native_cache+bytes.fromhex('60de0966ab19620461b0a501')+refine
patched_color,patched_rest=code(patched,'BMDataManager','colorItemGrp')
assert patched_rest==b'\x00'
assert patched_color==(
    expected[:at]+bytes([0x10])+(len(expected)-at-4).to_bytes(3,'little',signed=True)+
    b'\x09'+b'\x02'*(len(native_cache)-5)+expected[at+len(native_cache):]+tail+
    bytes([0x10])+(at+4-len(expected)-len(tail)-4).to_bytes(3,'little',signed=True))
assert old.count(low)==0  # colorItemGrp uses the original literal "low", not StageQuality.LOW
fallback=bytes.fromhex('60de0966ab192ca8c00261b0a501')
assert fallback in code(patched,'BMDataManager','colorItemGrp')[0]

# Check each actual UI dispatch retains its original args and now supplies
# true. The jump and return label leave all original branch offsets valid.
call=bytes.fromhex('4fce3902')
for method,args_list in [
    ('createInventoryTileListItem2Sub',['d062106213']),
    ('createInventoryTileListItem',['d0620c620a66ed0b','d0620cd0d066a236d146aa3902']),
    ('createItem_basedOnPlayerItemID',['d062096215']),
    ('itemGrpLoaded',['d0d36204']),
    ('createItemTileListItem',['d0620bd3']),
]:
    old,rest=code(original,'BMDataManager',method)
    expected=bytearray(old)
    for arg_hex in args_list:
        args=bytes.fromhex(arg_hex)
        old_call=args+call
        assert bytes(expected).count(old_call)==1
        at=expected.index(old_call);stop=at+len(old_call)
        replacement=args+b'\x26'+call[:-1]+b'\x03'
        tail=len(expected)
        expected[at:stop]=bytes([0x10])+(tail-at-4).to_bytes(3,'little',signed=True)+b'\x09'+b'\x02'*(len(old_call)-5)
        expected.extend(replacement)
        expected.extend(bytes([0x10])+(at+4-tail-len(replacement)-4).to_bytes(3,'little',signed=True))
    if method=='itemGrpLoaded':
        hook=b'\x60'+game.enc(cls)+b'\x24\x12\xd1\x24\x01\x24\x01\x4f'+game.enc(cls+2)+b'\x04'
        expected=expected[:2]+hook+expected[2:]
    actual,new_rest=code(patched,'BMDataManager',method)
    assert actual==bytes(expected) and rest==new_rest,method

# The size guard prevents any full-size BMItem from changing its cache.
old,rest=code(original,'BMItem','initialize')
prep=b'\x60'+game.enc(cls)+b'\x24\x12\x62\x04\xd2\xd3\x4f'+game.enc(cls+2)+b'\x04'
actual,new_rest=code(patched,'BMItem','initialize')
assert actual==old[:2]+prep+old[2:] and rest==new_rest
for method,idx in [('convertMeIntoBitmap',3574),('createAssetsBitmap',3572)]:
    old,rest=code(original,'BMItem',method)
    smooth=b'\x60'+game.enc(cls)+b'\x24\x13\xd0\x66'+game.enc(idx)+b'\x4f'+game.enc(cls+2)+b'\x02'
    actual,new_rest=code(patched,'BMItem',method)
    assert actual==old[:-1]+smooth+old[-1:] and rest==new_rest
helper=Path('scripts/MechGraphics.as').read_text()
wrapper=Path('scripts/fix_admin_ui.py').read_text()
assert 'p>0 && a>0' in wrapper
assert '["cacheAsBitmapMatrix"]=null' in helper and 'Bitmap(value).smoothing=true' in helper
assert 'stagePointer,p==0' in wrapper
assert 'MechGraphics.prepareMech' in wrapper
original_mech,rest=code(original,'BMMechView','buildItems')
actual_mech,new_rest=code(patched,'BMMechView','buildItems')
hook=b'\x60'+game.enc(cls)+b'\x24\x1b\xd0\x4f'+game.enc(cls+2)+b'\x02'
assert actual_mech==original_mech[:-1]+hook+original_mech[-1:] and rest==new_rest
assert 'view.stage && high(view.stage)' in helper
assert 'replacement.drawWithQuality(part,new Matrix(d,0,0,d),null,null,null,true,StageQuality.BEST)' in helper
assert 'Event.ADDED_TO_STAGE' in helper and 'st.fullScreenWidth/st.stageWidth' in helper
assert 'bitmap.width=w;' in helper and 'bitmap.height=h;' in helper
assert 'if (!high(st)' in helper
assert 'MechGraphics.title' not in Path('scripts/AdminUI.as').read_text()
print('Native quality SWF checks passed: original settings, 6 UI coloring calls, native GPU icon draw refinement, HIGH native mech cache and original loading/LOW branch retained.')

# Visual preference persistence preserves native setter and original values.
old_pref,rest=code(original,'BMScreenProfileOptions','refreshGameSettings')
actual_pref,new_rest=code(patched,'BMScreenProfileOptions','refreshGameSettings')
pref=b'\x60'+game.enc(cls)+b'\x24\x1d\xd1\x4f'+game.enc(cls+2)+b'\x02'
assert actual_pref==old_pref[:-1]+pref+old_pref[-1:] and rest==new_rest
assert 'savePreference(key:String)' in helper and 'applyPreferences(gameData)' in wrapper
