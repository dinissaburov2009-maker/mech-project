"""Captured premium offers and native local-only buy/HP hook checks."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
    rows=json.loads(z.read('original_capture_clean.json'))['initial']['general']['premiumPackages']
assert sorted((r['premiumPackageID'],r['durationHours'],r['tokens'],r['visualID'],r['sortID'],r['specialBanner']) for r in rows.values())==[(1,720,1250,1,1,1),(2,168,300,2,2,2),(3,72,140,3,3,0),(4,24,50,4,4,0),(5,8,22,5,5,0)]
assert all(r['tokens']==r['costTokensDefault'] for r in rows.values())
source=Path('scripts/LocalPremiumShop.as').read_text(); ui=Path('scripts/fix_admin_ui.py').read_text()
assert 'p.removeFromTokens(cost)' in source and 'raw.tokens=p.tokens;raw.premiumAccountTime=until;' in source
assert 'raw.tokens!==oldTokens' in source and 'Number(raw.premiumAccountTime)!=oldTime' in source
assert 'dm.saveGuestData(' not in source and 'raw.tokens=oldRawTokens;raw.premiumAccountTime=oldRawTime;' in source
assert 'consumed[info]' in source and 'item.discount)>0' in source
assert source.index('commit(dm,uint(offer.tokens)')<source.index('pub.pub(pub.MESSAGE_PREMIUM_PACKAGE_BOUGHT')
assert 'Math.max(now,oldTime)+hours*3600' in source and 'row.hp=Math.ceil(row.hp*1.2)' in source
assert 'dm.raidData.isRaidInProgress()' in source and 'isTutorialActive()' in source
assert 'LocalPremiumShop.boostFreshStats(row)' in Path('scripts/LocalCampaignTeam.as').read_text()
# Source native timer is absolute epoch, and native max-HP calculation already uses exactly 1.2.
d=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti')
assert 'return this.premiumAccountTime > this.currentTime;' in (d/'managers/BMDataManager.as').read_text()
assert 'Math.ceil(_loc2_.hpMax * 1.2)' in (d/'screens/missionBaseMap/BMScreenMissionBaseMap.as').read_text()
assert '"+50% "' in (d/'screens/shop/BMShopPremiumInfoCard.as').read_text()
if len(sys.argv)>1:
    for tag,_,data in g.read_swf(sys.argv[1])[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMShopManager' not in classes:continue
        admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
        def code(c,m):
            r=g.Reader(abc,bodies[classes[c][m][1]][0]);n=r.many(5)[-1];return abc[r.p:r.p+n]
        prefix=b'\x60'+g.enc(admin)+b'\x24'
        assert bytes.fromhex('60852b60e4ae0160df015301420061e235') in code('BMShopManager','showPremium')
        assert prefix+bytes([105]) in code('BMShopManager','showPremium')
        assert prefix+bytes([106])+b'\xd1\xd2' in code('BMShopManager','buyPremium')
        assert prefix+bytes([107]) in code('BMShopManager','showBuyMoreTokensYesNoPopup')
        assert prefix+bytes([108])+b'\x62\x10' in code('BMDataManager','createMissionLocally')
        break
    else:raise AssertionError('No native game ABC')
print('Five captured premium rows; native token-only callback, durable exact two-field save, expiry, fresh campaign HP hooks.')
