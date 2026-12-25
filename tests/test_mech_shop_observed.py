"""Owner-supplied original card evidence, not server package or level evidence."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()));import offline_catalog as c
r,_,_=c.catalog();by={v['itemID']:v for v in r}
m=json.loads(Path('data/shop_mech_observations.json').read_text());offers=m['mechs']
assert m['source_commit']=='2d4884f988b3be3b390191507b469eba4157cc7e'
assert [(x['name'],x['price_tokens'],len(x['cards'])) for x in offers]==[('Rock Demolisher',700,14),('Angry Blacksmith',950,14),('Lumberjack',1450,14),('Gushing Flame',700,14),('Heating Master',1150,15),('Molten Lava',1900,15),('Lightning Slicer',650,13),('Power Shortage',800,15),('Fierce Plasma',1400,13)]
assert [sum(q['visible_rarity']==3 for q in x['cards']) for x in offers]==[0,0,2,0,1,2,0,0,1]
assert sum(len(q['level1_candidates'])>1 for x in offers for q in x['cards'])==1
assert {q['id'] for q in offers[1]['cards'][0]['level1_candidates']}=={21101,25626}
for x in offers:
    assert len(set(q['slot_inferred'] for q in x['cards']))==len(x['cards'])
    for q in x['cards']:
        assert not q['level_verified'] and q['match_score']>.5
        for can in q['level1_candidates']:
            v=by[can['id']];assert v['fullName']==can['name'] and v['displayLevel']==1 and v['specialStatus']==q['visible_rarity'] and v['damageType']==q['visible_element'] and v['_grp']==q['graphic'] and q['slot_inferred'].startswith(v['type'])
s=Path('scripts/LocalMechShop.as').read_text();assert 'No tokens spent.' in s and 'Local preview: item levels not captured.' in s and 'new M(id,id,offer.price_tokens,0,offer.name,key,true)' in s
assert 'removeFromTokens' not in s and 'addPlayerItem' not in s and 'remoteM' not in s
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
print('127 owner-observed cards, exact rarity/element/graphics and 126 unambiguous families; level and server purchase unknown, local preview only.')
