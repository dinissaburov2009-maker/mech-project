"""Audit Boost/Transform/Ascension chains against the native client.
Optional argument: patched SWF from the APK build. No invented prices.
"""
from pathlib import Path
import math
import sys
import zipfile
import json
from collections import Counter
sys.path.insert(0,str(Path('scripts').resolve()))
sys.path.insert(0,str(Path('tools').resolve()))
import offline_catalog as c
import local_campaign as g

rows,mapping,_=c.catalog()
byid={r['itemID']:r for r in rows}
equipment=[r for r in rows if r['type'] in c.TYPES.values()]
counts=Counter()

def native_upgrade(i,power,source,boost_preview=False,ascension=False):
    """Native BMUpgradeManager.getUpgradeData arithmetic on the exact records."""
    current=byid[i]
    cost=0.0
    if current['upgradeGoldCost']<=0 and current['upgradeToItemID']>0:
        if current['ascensionGoldCost']==0 and not boost_preview:
            return byid[current['upgradeToItemID']],0,current['evolutionGoldCost']
        if current['ascensionGoldCost']>0 and ascension:
            return byid[current['upgradeToItemID']],0,current['ascensionGoldCost']
    while current['upgradeGoldCost']>0 and source>0:
        to_level=current['powerToUpgrade']-power
        span=current['powerToUpgrade']-current['minPowerToHave']
        assert 0<to_level<=span
        used=min(to_level,source)
        cost+=used/span*current['upgradeGoldCost']
        source-=used
        if used==to_level:
            current=byid[current['upgradeToItemID']]
            power=current['minPowerToHave']
        else:
            power+=used
    return current,power,math.ceil(cost)

for item in equipment:
    nxt=byid.get(item['upgradeToItemID'])
    if item['upgradeGoldCost']>0:
        counts['boost']+=1
        span=item['powerToUpgrade']-item['minPowerToHave']
        assert span>0 and nxt and nxt['chainID']==item['chainID']
        assert nxt['specialStatus']==item['specialStatus']
        assert nxt['minPowerToHave']==item['powerToUpgrade']
        out,power,cost=native_upgrade(item['itemID'],item['minPowerToHave'],span,True)
        assert out==nxt and power==nxt['minPowerToHave'] and cost==item['upgradeGoldCost']
        if span>1:
            out,power,cost=native_upgrade(item['itemID'],item['minPowerToHave'],span-1,True)
            assert out==item and power==item['powerToUpgrade']-1
            assert cost==math.ceil((span-1)/span*item['upgradeGoldCost'])
    elif nxt:
        ascend=item['ascensionGoldCost']>0
        counts['ascend' if ascend else 'transform']+=1
        assert nxt['chainID']==item['chainID'] and nxt['specialStatus']>item['specialStatus']
        assert nxt['minPowerToHave']==0 and nxt['weight']==item['weight']
        out,power,cost=native_upgrade(item['itemID'],item['minPowerToHave'],0,False,ascend)
        assert out==nxt and power==0 and cost==item['ascensionGoldCost' if ascend else 'evolutionGoldCost']>0
    else:
        counts['terminal']+=1
        out,power,cost=native_upgrade(item['itemID'],item['minPowerToHave'],1000000)
        assert out==item and cost==0
assert counts==Counter(boost=24278,transform=398,ascend=206,terminal=274)
with zipfile.ZipFile('reports/capture.zip') as archive:
    data=json.loads(archive.read("original_capture_clean.json"))["initial"]
assert data['general']['boostConfigDB']==dict(subtypeContributionBonus=.1,elementContributionBonus=.1)
print('Verified original upgrade edges:',dict(counts))
print('Native boost config: element and subtype +10% each.')

def read_methods(path):
    for tag,_,d in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=d[d.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMUpgradeManager' not in classes:continue
        def body(name):
            s,e,_=bodies[classes['BMUpgradeManager'][name][1]]
            r=g.Reader(abc,s);r.many(4);n=r.u()
            return abc[r.p:r.p+n]
        return abc,names,body
    raise AssertionError('Upgrade manager missing')

if len(sys.argv)>1:
    a,n,old=read_methods('raw_assets/bmmClientCC.swf')
    _,_,new=read_methods(sys.argv[1])
    for name in ('getUpgradeData','calcSourcePower','getPlayerItemIdsForBoost','getPlayerItemIdsForTransform','updateUpgradeChanges'):
        assert old(name)==new(name),(name,'native upgrade logic modified')
    old_code=old('onUpgardeComplete')
    anchor=bytes.fromhex('d0d066fa45d066fb454ffe4502')
    assert old_code.count(anchor)==1
    at=old_code.index(anchor)+len(anchor)
    s=g.string_ids(a)
    enc=g.enc
    commit=(bytes.fromhex('60852b66f4384fe04600')+
            bytes.fromhex('60852b2c')+enc(s['saveGuestData'])+b'\x4f'+enc(7509)+b'\x01')
    guard=bytes.fromhex('608e2b46b5430011')+len(commit).to_bytes(3,'little')
    assert new('onUpgardeComplete')==old_code[:at]+guard+commit+old_code[at:]
    assert new('doUpgarde').endswith(old('doUpgarde')[2:])
    print('Verified actual patched SWF: original calculations/UI preserved, local index/save before UI, tutorial bypass.')
