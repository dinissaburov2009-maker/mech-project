"""Captured token-to-gold offers, guest-only dispatch and native invariants."""
import json,re,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
    offers=json.loads(z.read('original_capture_clean.json'))['initial']['general']['goldPackagesDB']
source=Path('scripts/LocalGoldShop.as').read_text()
items={i:(int(c),int(gold)) for i,c,gold in re.findall(r'(\d+):\{cost:(\d+),gold:(\d+)\}',source)}
assert items=={i:(r['costTokens'],r['gold']) for i,r in offers.items()}
assert all(r['goldPackageID']==int(i)==r['visual']==r['sortID'] and 'costTokensDefault' not in r for i,r in offers.items())
assert 'dm.goldPackagesDB=rows;' in source
assert 'new C(title,"",id,offer.cost,0,offer.gold,id,banner,id)' in source
assert 'PKG+"shop.BMGoldPackageData"' in source
titles=json.loads(re.search(r'var title:String=(\[.*?\])\[id\]',source).group(1))
banners=json.loads(re.search(r'var banner:int=(\[.*?\])\[id\]',source).group(1))
assert all(titles[int(i)]==r['title'] and banners[int(i)]==r['banner'] and r['bonus']=='' for i,r in offers.items())
assert "g.step('general', own('doGetInitialData_setGeneralParameters'" in Path('scripts/fix_features.py').read_text()
assert 'doGetInitialData_settingsAndProfile' not in Path('scripts/fix_features.py').read_text()
assert 'Number(old.gold)+gold>2147483647' in source
assert 'old.tokens<cost' in source
assert 'new Dictionary(true)' in source and '||consumed[info])return;' in source
assert 'item.currency!=1||qty!=1||!matching' in source
assert 'Number(String(item.price).split(",").join(""))!=offer.cost' in source
sequence=['p.gold=Number(old.gold)+gold;', 'p.removeFromTokens(cost);','dm.saveGuestData("local gold purchase");','dm.guestSharedObject.flush()!="flushed"','p.gold=old.gold; p.tokens=old.tokens; p.tokens_bonus=old.bonus; p.tokens_supporter=old.support;', 'dm.saveGuestData("local gold rollback");','commit(dm,offer.cost,offer.gold);','consumed[info]=true;','displayQuestionOrNotification("goldBought",offer.gold,offer.cost);','screenGlobalShop.refreshGoldTokensTexts()']
positions=[source.index(s) for s in sequence]
assert positions==sorted(positions)
assert 'remoteM' not in source and 'socketM' not in source and '.goldBought(' not in source
def native(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMShopManager' not in classes:continue
        def body(owner,name):
            r=g.Reader(abc,bodies[classes[owner][name][1]][0]); n=r.many(5)[-1]
            return abc[r.p:r.p+n]
        return names,body
    raise AssertionError('no game ABC')
names,body=native(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
_,old=native('raw_assets/bmmClientCC.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
assert names[admin+2][2]=='localBase'
enc=g.enc
for i,k in [(5509,'dataM'),(6946,'player1PlayerID'),(7187,'LOCAL_PLAYER_ID'),(9406,'currentCategory'),(9517,'category_gold')]:
    assert names[i][2]==k
dm=b'\x60'+enc(5509)
local=dm+b'\x66'+enc(6946)+dm+b'\x66'+enc(7187)
def dispatch(op,args=b'\xd0'):
    return b'\x60'+enc(admin)+bytes([0x24,op])+args+b'\x4f'+enc(admin+2)+enc(1+len(args))
category=b'\xd0\x66'+enc(9406)+b'\xd0\x66'+enc(9517)
buy=dispatch(70,b'\xd1\xd2')+b'\x47'
low=dispatch(71,b'\xd0\xd1')+b'\x47'
prep=dispatch(72)
premium_category=b'\xd0\x66'+enc(9406)+b'\xd0\x66'+enc(9520)
premium_low=dispatch(107,b'\xd0\xd1')+b'\x47'
both=category+g.jump(len(low),0x14)+low+premium_category+g.jump(len(premium_low),0x14)+premium_low
guards={'buyGold':local+g.jump(len(buy),0x14)+buy,
        'showBuyMoreTokensYesNoPopup':local+g.jump(len(both),0x14)+both,
        'showGoldPackages':local+g.jump(len(prep),0x14)+prep}
for method,guard in guards.items():
    original=old('BMShopManager',method)
    assert body('BMShopManager',method)==original[:2]+guard+original[2:],method
for owner,method in [('BMShopManager','goldBought'),('BMShopManager','showCustomization'),('BMShopManager','onGoldPackageSelect'),('BMScreenShopItemInfo','buyClickedSub')]:
    assert body(owner,method)==old(owner,method),(owner,method)
print('Gold shop: exact four captured rows, unchanged native gold tiles/info/confirmation, local-only dispatch, persistence/rollback and duplicate guard.')
