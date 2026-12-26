"""Flying-drone displayLevel one must not bypass native Divine black tint."""
from pathlib import Path
import sys
sys.path[:0]=[str(Path('tools').resolve()),str(Path('scripts').resolve())]
import local_campaign as g
import offline_catalog as c

def methods(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMMechBattleData' not in classes:continue
        def get(owner,method):
            s,e,_=bodies[classes[owner][method][1]]
            r=g.Reader(abc,s);r.many(4);n=r.u();return abc[r.p:r.p+n]
        return names,get
    raise AssertionError('native gameplay ABC missing')
rows,_,_=c.catalog()
drones=[d for d in rows if d['type']=='drone' and d['specialStatus']==10]
assert len(drones)==29 and all(d['displayLevel']==1 and d['minPowerToHave']==0 for d in drones)
assets=Path('extracted/itemsLibrary1/scripts/com/supermechs/itemsLibrary1')
for d in drones:
    assert 'public var mcColor:' in (assets/(d['_grp']+'.as')).read_text(),d['fullName']
# Confirm actual native resolver source: Divine checked before level 1;
# other level-1 records emit 0, and all 29 native art symbols have mcColor.
dm=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as').read_text()
assert 'if(param1 == ItemRarityResolver.RARITY_ASCENDED)\n         {\n            return 21;' in dm
assert 'if(param2 == 1)\n         {\n            return 0;' in dm
assert 'this.colorsDB[21] = 2105376;' in dm
n,original=methods('raw_assets/bmmClientCC.swf');_,actual=methods(sys.argv[1])
old=bytes.fromhex('60852bd246a43901742a630624010e140000')
follow=bytes.fromhex('60852bd066da04d066d60366c40546aa390274d7')
code=original('BMMechBattleData','createDrone')
assert code.count(old+follow)==1
assert actual('BMMechBattleData','createDrone')==code.replace(old+follow,b'\x02'*len(old)+follow)
# Existing paint branch, item-id help preview, inventory and native color
# semantics stay unchanged. No migration or catalog mutation occurs.
for cls,m in [('BMMechDrone','initializeSub'),('BMDataManager','getItemPowerColorID'),('BMDataManager','getItemIDPowerColorID'),('BMDataManager','getItemColorByLevel'),('BMDataManager','colorItemGrp'),('BMDataManager','createInventoryTileListItem2Sub')]:
    assert actual(cls,m)==original(cls,m),(cls,m)
print('PASS: all 29 Divine drone art symbols, exact native black rarity tint, explicit paint and ordinary level-1 unchanged; flying drone visual-only hook.')
