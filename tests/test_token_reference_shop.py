"""Exact observed region reference cards; never real payments/ads or grant."""
import json,re,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g
s=Path('scripts/LocalTokenReferenceShop.as').read_text()
rows=json.loads(re.search(r'OFFERS:Array=(\[.*?\]);',s,re.S).group(1))
assert rows==[["4","25 x 30 days","149 RUB",0,"30 DAY PASS"],["997","","COME LATER",0,""],["3","530","299 RUB",0,""],["1","50","25 RUB",0,""],["2","250","149 RUB",0,""],["4","1,100","790 RUB",0,""],["5","2,900","1290 RUB",1,""],["6","6,500","2599 RUB",2,""]]
with zipfile.ZipFile('reports/capture.zip') as z: packages=json.loads(z.read('original_capture_clean.json'))['initial']['tokenPackages']
for row in rows[2:]:
    assert any(p['platformID']==3 and p['tokens']==int(row[1].replace(',','')) and p['visualID']==int(row[0]) and p['specialBanner']==row[3] and p['isActive'] and not p['starterPackID'] for p in packages.values())
assert 'view.onSelect=refuse' in s and 'card.titleTop=i==0?"30 DAY PASS • OFFLINE":"OFFLINE"' in s
assert all(t not in s for t in ('socketM','remoteM','openBuyTokensPage','purchaseProduct','giveReward','saveGuestData','myProfile.tokens','tokens_buyPackage'))
def native(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMShopManager' not in classes:continue
        r=g.Reader(abc,bodies[classes['BMShopManager']['showTokens'][1]][0]);n=r.many(5)[-1]
        return names,abc[r.p:r.p+n]
    raise AssertionError('no shop bytecode')
names,c=native(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF);_,orig=native('raw_assets/bmmClientCC.swf')
a,=[i for i,v in names.items() if v[2]=='MechAdmin']
enc=g.enc;dm=b'\x60'+enc(5509);local=dm+b'\x66'+enc(6946)+dm+b'\x66'+enc(7187)
handled=(b'\x60'+enc(a)+b'\x24\x6d\xd0\x66'+enc(9405)+b'\x4f'+enc(a+2)+b'\x02'
         +b'\xd0\xd0\x66'+enc(9515)+b'\x68'+enc(9399)+b'\xd0\x20\x68'+enc(9401)+b'\x47')
assert c==orig[:2]+local+g.jump(len(handled),0x14)+handled+orig[2:]
print('Native reference Tokens cards: exact observed regional rows, local-only selection refusal, no real payments/ads or grants.')
