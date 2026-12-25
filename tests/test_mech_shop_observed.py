"""Owner-supplied original card evidence, not server package or level evidence."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()));import offline_catalog as c
r,_,_=c.catalog();by={v['itemID']:v for v in r}
m=json.loads(Path('data/shop_mech_observations.json').read_text());offers=m['mechs']
assert m['source_commit']=='2d4884f988b3be3b390191507b469eba4157cc7e'
assert [(x['name'],x['price_tokens'],len(x['cards'])) for x in offers]==[('Rock Demolisher',700,14),('Angry Blacksmith',950,14),('Lumberjack',1450,14),('Gushing Flame',700,14),('Heating Master',1150,15),('Molten Lava',1900,15),('Lightning Slicer',650,13),('Power Shortage',800,15),('Fierce Plasma',1400,15)]
# Independent full-grid audit: 15 possible border positions per screenshot, including row3 col4/5.
assert sum(len(x['cards']) for x in offers)==129
assert [(q['index'],q['slot_inferred'],q['level1_candidates'][0]['id']) for q in offers[8]['cards'][-2:]]==[(14,'module4',13131),(15,'module5',12561)]
assert [sum(q['visible_rarity']==3 for q in x['cards']) for x in offers]==[0,0,2,0,1,2,0,0,1]
assert sum(len(q['level1_candidates'])>1 for x in offers for q in x['cards'])==0
assert {q['id'] for q in offers[1]['cards'][0]['level1_candidates']}=={25626}
assert sum(q['level_verified'] for x in offers for q in x['cards'])==1
assert offers[1]['cards'][0]['level_verified'] and all(by[25626][k]==v for k,v in offers[1]['cards'][0]['verified_stats'].items())
for x in offers:
    assert len(set(q['slot_inferred'] for q in x['cards']))==len(x['cards'])
    for q in x['cards']:
        assert q['match_score']>.5
        for can in q['level1_candidates']:
            v=by[can['id']];assert v['fullName']==can['name'] and v['displayLevel']==1 and v['specialStatus']==q['visible_rarity'] and v['damageType']==q['visible_element'] and v['_grp']==q['graphic'] and q['slot_inferred'].startswith(v['type'])
s=Path('scripts/LocalMechShop.as').read_text();assert 'local item levels are 1 (mostly inferred)' in s and 'new M(id,id,offer.price_tokens,0,offer.name,key,true)' in s
assert 'remoteM' not in s and 'socketM' not in s and 'saveGuestData(' not in s
assert 'root[STATE]=next' in s and 'raw.tokens=p.tokens' in s and 'if(s.bought[String(id)])' in s and 'next.pending=0' in s
assert 'm.row.equipped=m.equipped;m.row.equipmentID=m.equipmentID' in s and 'holder.items.length=len' in s
assert 'root.items=holder.items.concat()' in s and 'dm.addPlayerItemDataToInventory' in s and 'sameItems(dm)' in s
# Native guest load assigns sequential IDs from serialized row order; accept
# only exact semantic equality with unique IDs, or the exact native reindex.
assert 'if(a[i][k]!=b[i][k])return false' in s and 'rawIDs[String(rawID)]' in s and 'liveIDs[String(liveID)]' in s
assert 'if(liveID!=i+1)nativeReindex=false' in s and 'return exact||nativeReindex' in s
# Independent scenario: gapped raw [6..86], native [1..81], unchanged
# semantic contents; duplicate/raw conflict or arbitrary live order disallowed.
def native_identity(raw,live):
    if len(raw)!=len(live): return False
    ar=[x[0] for x in raw]; br=[x[0] for x in live]
    return all(x[1:]==y[1:] for x,y in zip(raw,live)) and all(isinstance(n,int) and 0<n<=4294967295 for n in ar+br) and len(set(ar))==len(ar) and len(set(br))==len(br) and (ar==br or br==list(range(1,len(br)+1)))
raw=[(i+6,'same-item',0,0) for i in range(81)];live=[(i+1,*x[1:]) for i,x in enumerate(raw)]
assert native_identity(raw,live) and native_identity(raw,raw)
assert not native_identity([raw[0],raw[0],*raw[2:]],live)
assert not native_identity(raw,[(i+2,*x[1:]) for i,x in enumerate(raw)])
assert not native_identity(raw,[(*live[0][:1],'different-item',0,0),*live[1:]])
assert 'displayCustomYesNoQuestion' in s and 'Existing equipment stays in your inventory.' in s and 'Inventory full.' in s
assert 'LocalMechShop.restore(menu)' in Path('scripts/fix_admin_ui.py').read_text()
# Native hooks preserve the original visual shop and its real item preview grid.
if len(sys.argv)>1:
    sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
    for tag,_,data in g.read_swf(sys.argv[1])[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMShopManager' not in classes:continue
        admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
        def code(m):
            rd=g.Reader(abc,bodies[classes['BMShopManager'][m][1]][0]);n=rd.many(5)[-1];return abc[rd.p:rd.p+n]
        prefix=b'\x60'+g.enc(admin)+b'\x24'
        for method,op in [('useMechsShop',110),('onMechSelect',111),('tryToBuyMech',112)]:assert prefix+bytes([op]) in code(method)
        break
    else:raise AssertionError('No native game ABC')
print('129 observed item families/rarities; one exact L1, 128 inferred; local token purchase/pending/redeem preserves previous equipment.')
