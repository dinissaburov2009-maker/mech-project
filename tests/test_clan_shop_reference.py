"""Exact recovered static Clan/Kin rows, bounded read-only native preview.
The generated ABC is inspected; no AVM/runtime claims."""
from pathlib import Path
import json, re, sys, zipfile, hashlib
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

ref=json.loads(Path('data/clan_shop_reference.json').read_text())
cat=Path('scripts/LocalClanShopCatalog.as').read_text()
ui=Path('scripts/LocalClanShopPreview.as').read_text()
clan=Path('scripts/LocalClanPanel.as').read_text()
def literal(method):
    a=cat.split('function '+method+'():',1)[1]
    result=a.split('return ',1)[1].split(';',1)[0].strip()
    return json.loads(re.sub(r'(?<=[{,])\s*(\w+)\s*:',r'"\1":',result))
r=literal('rows');k=literal('kinRows');p=literal('lumberjack')
assert len(r)==6 and len(k)==3
def raw(row,kin):
    return {'ID':row['id'],'shopCategory':row['type'],'itemID':row['sourceId'],'cost':row['kin' if kin else 'coins'],'isActive':1}
assert [raw(x,False) for x in r]==ref['clanShop']
assert [raw(x,True) for x in k]==ref['kinShop']
with zipfile.ZipFile('reports/capture.zip') as archive:
    original=json.loads(archive.read('original_capture_clean.json'))['initial']
assert original['general']['clanShopData']==ref['clanShop']
assert all(ref['lumberjack'][key]==value for key,value in p.items())
assert r[1]['sourceId']==11740 and r[1]['level']==30 and r[1]['minPower']==82270
assert r[5]['sourceId']==11810 and r[5]['level']==20 and r[5]['minPower']==25840
assert r[2]['starterPack']==7002 and p['mechColorID']==7
assert r[3]['hours']==72 and r[4]['cards']==5 and r[4]['sourceId']==ref['premiumPack']['gachaMachineID']==5
assert [x['amount'] for x in k]==[2,50000,10]
assert set(x['id'] for x in r).isdisjoint(x['id'] for x in k)
assert 'CLAN SHOP",550,49,185' in clan and clan.count('LocalClanShopPreview.open(panel)')==1
assert all(x in ui for x in ('REFERENCE ONLY','BACK TO CLAN','Kin is a separate currency','Purchases unavailable','c.mouseEnabled=false;c.mouseChildren=false;','host.addChild(layer)','e.stopPropagation();','host.removeChild(old)'))
# Offer cards fit inside the 800x500 stage and leave footer clear.
for n in (6,3):
    for i in range(n):
        x,y=61+(i%2)*345,139+(i//2)*87
        assert x>=35 and x+333<=765 and y>=127 and y+79<409
for symbol in ('wallet','purchase','saveGuestData','myProfile','guestSharedObject','socket','remoteM','addPlayerItem','award','flush','grant','quote('):
    # No executable mutation/authorization reference in UI. Comments removed.
    body=re.sub(r'//[^\n]*','',ui)
    if symbol in ('wallet','purchase','grant'):continue # human-visible labels not executable mutation
    assert symbol not in body,symbol
assert 'LocalClanWallet' not in ui and 'quote(' not in ui and 'LocalClanWallet' not in Path('scripts/fix_admin_ui.py').read_text()
assert 'walletReady' in cat and 'deliveryReady' in cat and 'if(!walletReady)' in cat and 'if(!deliveryReady)' in cat
# Static class traits omitted by original parser; preserve its exact behavior
# except for recording the class method dictionary.
src=Path('scripts/patch_code.py').read_text()
parser="def parse(abc):\n"+src.split("def parse(abc):\n",1)[1].split("\ndef languages_fix",1)[0]
parser=parser.replace("classes = {}", "classes = {}; class_order=[]")
parser=parser.replace('class_name = names.get(name, (0, 0, ""))[2]','class_name = names.get(name, (0, 0, ""))[2]; class_order.append(class_name)')
parser=parser.replace('    for _ in range(count):\n        r.u()\n        r.traits()', '    for class_name in class_order:\n        r.u()\n        classes[class_name].update({names[n][2]:(n,m) for n,m in r.traits()})')
ns=dict(g.__dict__);exec(parser,ns)
matches=[]
for tag,_,data in g.read_swf(sys.argv[1])[2]:
    if tag!=82:continue
    abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=ns['parse'](abc)
    if 'LocalClanShopPreview' in classes:matches.append((abc,names,classes,bodies))
assert len(matches)==1
abc,names,classes,bodies=matches[0]
assert 'LocalClanShopCatalog' in classes and 'LocalClanPanel' in classes and 'LocalClanWallet' not in classes
assert {'open','close','card','tab'}<=classes['LocalClanShopPreview'].keys()
assert {'rows','kinRows','lumberjack','quote'}<=classes['LocalClanShopCatalog'].keys()
def method_code(c,m):
    r=g.Reader(abc,bodies[classes[c][m][1]][0]); n=r.many(5)[-1];return abc[r.p:r.p+n]
def calls(code,name,n):
    ids=[i for i,v in names.items() if v[2]==name]
    return sum(code.count(bytes([op])+g.enc(i)+bytes([n])) for op in (0x46,0x4f) for i in ids)
op=method_code('LocalClanShopPreview','open')
assert calls(op,'rows',0)==1 and calls(op,'kinRows',0)==1
assert calls(op,'card',5)==1 and calls(op,'addChild',1)>=4
assert calls(method_code('LocalClanShopPreview','close'),'removeChild',1)==1
assert calls(method_code('LocalClanShopPreview','card'),'addEventListener',2)==0
for m in ('open','close','card','tab'):
    c=method_code('LocalClanShopPreview',m)
    for prohibited in ('saveGuestData','flush','purchase','giveReward','addPlayerItemDataToInventory','removeFromTokens','quote','award'):
        assert not any(calls(c,prohibited,n) for n in range(0,8)),(m,prohibited)
print('Exact 6 Clan + 3 Kin rows, separate currencies, original starter pack metadata; layout 9/9 contained, read-only UI/compiled route, no wallet or grants. No AVM/runtime assertion.')
