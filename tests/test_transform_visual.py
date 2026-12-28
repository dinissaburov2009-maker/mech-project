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
# Keep the original shadow construction and exact old/new rarity palette.
# Wrap that native result exclusively in the GPU-local filter realization
# helper; the helper returns the same native MovieClip wrapper.
admin,=[i for i,v in new_names.items() if v[2]=='MechAdmin']
outline,=[i for i,v in new_names.items() if v[2]=='localTransformOutline']
movieclip,=[i for i,v in new_names.items() if v[0]==7 and v[2]=='MovieClip']
hook=b'\x60'+enc(admin)+original_return[:-1]+b'\x62\x05\x46'+enc(outline)+b'\x02\x80'+enc(movieclip)+b'\x48'
assert actual('BMScreenHangerTransformComplete','createItemImage')==painted[:-len(original_return)]+hook
# Native preview silhouette, rarity palette, animation and power-color resolver unchanged.
for cls,method in [('BMScreenHangerTransformComplete','refreshScreen'),('BMUpgradeTransformPanel','showItemAfterTransformationSub'),('BMDataManager','getItemColorByLevel'),('BMDataManager','getItemIDPowerColorID'),('BMDataManager','colorItemGrp'),('BMItemShadowImage','createItemShadowImage')]:
    # static method registration may not be exposed in the parser; check its original source below.
    if cls=='BMItemShadowImage':continue
    assert original(cls,method)==actual(cls,method),(cls,method)
shadow=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/utils/BMItemShadowImage.as').read_text()
assert 'new GlowFilter(param5,1,2,2,10,3,false,false)' in shadow
helper_source=Path('scripts/LocalUpgradeResult.as').read_text()
assert 'if(!localMobile())return clip;' in helper_source
assert 'if(!st || !st.wmodeGPU || wrapper.numChildren!=1)return clip;' in helper_source
assert 'new GlowFilter(rarityColor,1,2,2,10,3,false,false)' in helper_source
assert 'nativeGlow.knockout)return clip;' in helper_source
assert 'const density:Number=3.6;' in helper_source
assert 'image.scaleX=image.scaleY=1/density;' in helper_source
assert 'source.drawWithQuality(wrapper,new Matrix(density,0,0,density,-left,-top)' in helper_source
assert 'filtered.applyFilter(source,source.rect,new Point(),glow)' in helper_source
assert 'width>1024||height>1024||width*height>1048576' in helper_source
assert 'if(after.isEmpty() || !after.containsRect(before) || after.equals(before))return clip;' in helper_source
assert helper_source.index('wrapper.addChild(image);') < helper_source.index('art.visible=false;') < helper_source.index('committed=true;')
assert 'if(filterCleared)wrapper.filters=original;' in helper_source
assert 'if(filtered)filtered.dispose();' in helper_source
assert 'if(source)source.dispose();' in helper_source
# Geometry proof for the production density and native 1→3→3.3→2.64 scale.
# These are source/model checks, not a physical GPU pixel measurement.
import math
for x,y,w,h in [(-50,-37,100,74),(-0.2,-0.6,17.33,30.77),(-35,-60,70,120)]:
    density=3.6;pad=8
    left=math.floor(x*density)-pad;top=math.floor(y*density)-pad
    right=math.ceil((x+w)*density)+pad;bottom=math.ceil((y+h)*density)+pad
    assert left/density < x and top/density < y
    assert right/density > x+w and bottom/density > y+h
    for scale in (1,3,3.3,2.4*1.1,3.6):
        assert 0 < 2*(scale/density) <= 2+1e-8
# The native default ElasticOut ratio uses amplitude1 and period0.3;
# its conservative mathematical envelope is 0..2. The helper also covers
# its actual transient overshoot around 0.135 of the tween.
for tick in range(10001):
    t=tick/10000
    ratio=2**(-10*t)*math.sin((t-.075)*2*math.pi/.3)+1
    assert 0 <= 3*(1+.1*ratio) <= 3.6+1e-8
# Independently expose native/compiled static method bodies, which the ordinary
# patch reader omits. Keep the patch reader itself untouched.
parser_text=Path('scripts/patch_code.py').read_text().split('def parse(abc):',1)[1].split('\ndef languages_fix',1)[0]
parser_text='def static_parse(abc):'+parser_text
parser_text=parser_text.replace('    classes = {}\n','    classes = {}; order = []\n',1)
parser_text=parser_text.replace('        methods = {names[n][2]: (n, m) for n, m in traits}','        order.append(class_name)\n        methods = {names[n][2]: (n, m) for n, m in traits}',1)
parser_text=parser_text.replace('    for _ in range(count):\n        r.u()\n        r.traits()','    for class_index in range(count):\n        r.u()\n        classes[order[class_index]+"::static"] = {names[n][2]:(n,m) for n,m in r.traits()}',1)
static_scope={'Reader':g.Reader};exec(parser_text,static_scope)
static_parse=static_scope['static_parse']
def static_method(path,owner,method):
    owner+='::static'
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=static_parse(abc)
        if owner not in classes or method not in classes[owner]:continue
        start,end,header=bodies[classes[owner][method][1]]
        r=g.Reader(abc,start);r.many(4);n=r.u()
        return names,abc[r.p:r.p+n],abc[start:end]
    raise AssertionError((path,owner,method))
for owner,method in [('BMItemShadowImage','createItemShadowImage'),('ItemRarityResolver','getItemTierColor')]:
    orig=static_method('raw_assets/bmmClientCC.swf',owner,method)[2]
    assert orig==static_method(sys.argv[1],owner,method)[2],(owner,method)
helper_names,helper_code,_=static_method(sys.argv[1],'LocalUpgradeResult','outline')
def uses(qname,opcodes):
    return any(op+enc(i) in helper_code for i,v in helper_names.items() if v[2]==qname for op in opcodes)
assert uses('wmodeGPU',(b'\x66',))
assert uses('drawWithQuality',(b'\x46',b'\x4f'))
assert uses('applyFilter',(b'\x46',b'\x4f'))
assert uses('getColorBoundsRect',(b'\x46',))
assert uses('filters',(b'\x66',b'\x61'))
assert uses('dispose',(b'\x46',b'\x4f'))
_,admin_code,_=static_method(sys.argv[1],'MechAdmin','localTransformOutline')
assert b'\xd1\xd2' in admin_code # receiver + both arguments to helper
print('PASS: exact native shadow construction, original animation, GPU-only bounded same-filter realization; reveal glow not enlarged >2 logical pixels (source/model, not Android visual)')
