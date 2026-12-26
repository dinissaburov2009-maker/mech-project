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

# Comparator: complete native mobile graphics code, including original
# permanent LOW reset, stock hidden mobile quality option controls, and
# original single-density color bitmap path. Verify code AND method headers.
exact = [('BMDataManager','colorItemGrp'),('BMExternalAssetsManager','finalizeAsset'),('BMItem','initialize'),('BMMechView','buildItems'),('BMClient','addedToStage'),('BMScreensManager','addScreen'),('BMScreensManager','removeScreen'),('BMMechView','initLoadItemGrp'),('BMMechView','itemGrpDoneLoading'),('BMMechView','onEnterFrameTrigger'),('BMScreenBattle','onEnterFrameTrigger'),('BMDataManager','colorMovieClip')]
for screen in ['BMScreenProfileOptions','BMScreenBattleOptions']:
    exact.extend((screen,m) for m in ['refreshScreen','refreshButtons','refreshQualityText','qualityMinusClicked','qualityPlusClicked','languageUpdate'])
for owner,method in exact:
    verify(owner,method,[])
    old_h=original[3][original[2][owner][method][1]][2]
    new_h=patched[3][patched[2][owner][method][1]][2]
    assert old_h==new_h,(owner,method,old_h,new_h)
low=bytes.fromhex('60de0966ab1960b1a50166b2a50161b0a501')
assert code(patched,'BMExternalAssetsManager','finalizeAsset')[0].count(low)==2
assert code(patched,'BMClient','addedToStage')[0].count(low)==1
# Keep unused name-pool slots so subsequent offline data strings preserve
# exact published indices; no rendering method or helper call references them.
assert sum(v[2] in ('localColoredBitmap','localColorQuality') for v in patched[1].values())==2
# Preserve local visual settings without touching native quality defaults.
cls,=[i for i,v in patched[1].items() if v[2]=='MechAdmin']
old,rest=code(original,'BMScreenProfileOptions','refreshGameSettings');actual,new_rest=code(patched,'BMScreenProfileOptions','refreshGameSettings')
pref=b'\x60'+game.enc(cls)+b'\x24\x1d\xd1\x4f'+game.enc(cls+2)+b'\x02'
assert actual==old[:-1]+pref+old[-1:] and rest==new_rest
helper=Path('scripts/MechGraphics.as').read_text();wrapper=Path('scripts/fix_admin_ui.py').read_text()
assert 'ORIGINAL MOBILE' in helper and 'savePreference(key:String)' in helper and 'applyPreferences(gameData)' in wrapper
assert 'drawWithQuality' not in helper and 'cacheAsBitmap' not in helper and 'disk.data.quality' not in helper and 'st.quality=' not in helper
assert 'MechGraphics.apply(st)' not in wrapper and 'MechGraphics.save(' not in wrapper
assert 'localColoredBitmap' not in wrapper and 'localColorQuality' not in wrapper
assert 'diagnosticInfo=info' in Path('scripts/AdminErrors.as').read_text()
assert 'MechGraphics.diagnostic(st)' in Path('scripts/AdminErrors.as').read_text()
print(f'ORIGINAL MOBILE comparator: {len(exact)} exact native renderer/quality methods and headers, native art tags, original LOW reset, no adaptive or renderer override; local breathing/particles preference retained.')
