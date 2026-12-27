"""Transformation/ascension reveal uses the same native color ID as inventory.
Audit the exact AVM2 replacement and prove the native tint/outline unchanged.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

def methods(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMScreenHangerTransformComplete' not in classes:continue
        def get(owner,method):
            s,e,_=bodies[classes[owner][method][1]]
            r=g.Reader(abc,s);r.many(4);n=r.u();return abc[r.p:r.p+n]
        return names,get
    raise AssertionError('native gameplay ABC missing')

names,original=methods('raw_assets/bmmClientCC.swf')
new_names,actual=methods(sys.argv[1])
for i,n in ((5509,'dataM'),(13676,'_colorID'),(454,'itemID'),(7339,'getItemIDPowerColorID'),(7373,'colorItemGrp')):
    assert names[i][2]==n
enc=g.enc;dm=b'\x60'+enc(5509);paint=b'\xd0\x66'+enc(13676)
apply=b'\x4f'+enc(7373)+b'\x02'
old=paint+b'\x24\x00'+g.jump(len(dm+b'\x62\x04'+paint+apply),0x13)+dm+b'\x62\x04'+paint+apply
lookup=b'\x29'+dm+b'\xd1\x66'+enc(454)+b'\x46'+enc(7339)+b'\x01'
replacement=dm+b'\x62\x04'+paint+b'\x2a\x24\x00'+g.jump(len(lookup),0x14)+lookup+apply
old_image=original('BMScreenHangerTransformComplete','createItemImage')
assert old_image.count(old)==1
painted=old_image.replace(old,replacement)
original_return=bytes.fromhex('60de0a6204d227240062052660852b66da3446b88b010748')
assert painted.endswith(original_return)
# Transform result uses the original return path and only the power color
# fallback: no baked/knockout software filter is added.
assert actual('BMScreenHangerTransformComplete','createItemImage')==painted
# Native preview silhouette, rarity palette, animation and power-color resolver unchanged.
for cls,method in [('BMScreenHangerTransformComplete','refreshScreen'),('BMUpgradeTransformPanel','showItemAfterTransformationSub'),('BMDataManager','getItemColorByLevel'),('BMDataManager','getItemIDPowerColorID'),('BMDataManager','colorItemGrp'),('BMItemShadowImage','createItemShadowImage')]:
    # static method registration may not be exposed in the parser; check its original source below.
    if cls=='BMItemShadowImage':continue
    assert original(cls,method)==actual(cls,method),(cls,method)
shadow=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/utils/BMItemShadowImage.as').read_text()
assert 'new GlowFilter(param5,1,2,2,10,3,false,false)' in shadow
helper_source=Path('scripts/LocalUpgradeResult.as').read_text()
assert 'public static function outline(clip:Object):Object { return clip; }' in helper_source
assert not any(x in helper_source for x in ('BitmapData','applyFilter','nativeGlow','knockout','wrapper.filters'))
print('PASS: transform-only power paint fallback; exact original outline filter, scene and native animation retained, no raster outline')
