"""Read-only evidence catalog of the original 18 Titan equipment templates.

Uses the repository's existing sanitized missionBossData and its pinned ItemCache
serializer. No account data, runtime changes, reward grants or fabricated boss
HP/level/rotation. Original item IDs and the existing offline remap are distinct.
"""
from pathlib import Path
import hashlib, json, re, zlib
from offline_catalog import SOURCE, catalog, decode, encode, native_ids

KEY = re.compile(r'^CLAN BOSS (PHYS|HEAT|ENERGY) ([1-6])$')
SLOTS = [('torso','torso',0),('leg','leg',0),
         *[(f'sideWeapon{i}','sideWeapon',i) for i in range(1,5)],
         *[(f'topWeapon{i}','topWeapon',i) for i in range(1,3)],
         ('drone','drone',0),('teleport','teleport',0),('charge','charge',0),('harpoon','harpoon',0)]
STATS = ('HPBase','HPAddon','energyBase','energyAddon','heatBase','heatAddon',
         'damageBase','damageAddon','damageType','damageHeat','damageHeatBase','damageHeatAddon',
         'damageEnergy','damageEnergyBase','damageEnergyAddon','uses','push','pushSelf',
         'resist1','resist2','resist3','rangeBase','rangeAddon','stepsPerWalk','stepsPerJump',
         'energyPerBlock','heatPerBlock','HPPerBlock','absorbRatio','costHeat','costEnergy','weight')
SOURCE_HASH='af2b0ed305df455e489dd5353d4941c9cac44004d858ef883f6c5cb011674bd8'

def build():
    source = json.loads(Path('original_server_data.json').read_text(encoding='utf-8-sig'))
    captured = source['missionBossData']
    gold_multiplier = int(source['generalSettings']['clanBossCoinsToGoldRewardMultiplier'])
    if gold_multiplier != 200: raise ValueError('Titan gold conversion source revision changed')
    expected={f'CLAN BOSS {element} {variant}' for element in ('PHYS','HEAT','ENERGY') for variant in range(1,7)}
    present={k for k in captured if k.startswith('CLAN BOSS ')}
    if present!=expected: raise ValueError('Titan template coverage changed')
    payload=SOURCE.read_bytes()
    if hashlib.sha256(payload).hexdigest()!=SOURCE_HASH: raise ValueError('ItemCache revision changed')
    raw=zlib.decompress(payload); records=decode(raw)
    if len(records)!=36269 or encode(records)!=raw: raise ValueError('Original ItemCache decode mismatch')
    by_original={x['itemID']:x for x in records}
    if len(by_original)!=len(records): raise ValueError('Duplicate original item ID')
    active,mapping,_=catalog(); by_runtime={x['itemID']:x for x in active}
    native=native_ids(); all_items={}; result={}
    for key in sorted(expected):
        record=captured[key]; element,variant=KEY.fullmatch(key).groups()
        allowed={s[0] for s in SLOTS}|{'name','color'}
        if set(record)-allowed or record['name']!=key or record['color'] is not None or not record['torso'] or not record['leg']:
            raise ValueError(('Invalid captured Titan row',key))
        slots=[]
        for field,typ,slot in SLOTS:
            ident=record.get(field,0)
            if not ident: continue
            item=by_original[ident]
            if item['type']!=typ: raise ValueError(('Titan slot type mismatch',key,field,ident))
            enemy=item['isDeprecated']
            if enemy:
                if ident in mapping or ident in by_runtime or ident in native or item['isInShop'] or item['chainID']!=ident or item['upgradeToItemID']>0:
                    raise ValueError(('Unsafe enemy-only ID',ident))
                runtime=ident
            else:
                runtime=mapping[ident]
                live=by_runtime[runtime]
                if any(live[k]!=item[k] for k in item if k not in ('itemID','chainID','upgradeToItemID')):
                    raise ValueError(('Remapped shared part data changed',ident))
            slots.append({'field':field,'type':typ,'slot':slot,'originalID':ident,'runtimeID':runtime})
            all_items[str(ident)]={'runtimeID':runtime,'type':typ,'subType':item['subType'],'name':item['fullName'],
                'enemyOnly':enemy,'chainID':item['chainID'],'upgradeToItemID':item['upgradeToItemID'],
                'group':item['_grp'],'animation':item['animation'],'stats':{k:item[k] for k in STATS}}
        # Suffix identifies equipment template, not boss level. Actual HP,
        # multiplier, tickets, paint/name and rotation require live preview.
        observed=None
        if key=='CLAN BOSS ENERGY 3':
            observed={'name':'SHOGUN MARK III','level':7,'maxHP':753000,'ticketsRequired':3000,
                'energy':1400,'energyRegeneration':0,'heat':700,'cooling':600,'resist1':100,'resist2':30,'resist3':80,
                'damageMultiplier':1,'colorID':21,'themeID':3,'provenance':'existing OfflineTitanBoss nonmember capture 2026-12-25'}
        result[key]={'element':element,'variant':int(variant),'slots':slots,'observedPreview':observed}
    enemies=sum(r['enemyOnly'] for r in all_items.values())
    if len(result)!=18 or len(all_items)!=103 or enemies!=102 or sum(len(r['slots']) for r in result.values())!=134:
        raise ValueError('Titan catalog coverage mismatch')
    if {k for k,v in all_items.items() if not v['enemyOnly']}!={'15150'} or all_items['15150']['runtimeID']!=40356:
        raise ValueError('Shared original max harpoon mapping changed')
    return {'version':1,'scope':'source-evidence-only','itemCacheSHA256':SOURCE_HASH,'rotationVerified':False,
        'rewardFormulaVerified':False,'runtimeActivated':False,'templates':result,'items':all_items,
        'evidence':{'capturedTemplates':18,'uniqueItems':103,'enemyOnly':102,'slots':134,'observedPreviewCount':1,
                    'goldPerClanCoin':gold_multiplier,'goldConversionSource':'generalSettings and BMScreenClanMenu clanBossCoinsClaimed',
                    'goldConversionOnly':True}}

def serialize(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':'),sort_keys=True)+'\n'

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
    out=Path('data/original_titan_loadout_catalog.json');s=serialize(build())
    if a.check:
        if out.read_text(encoding='utf-8')!=s: raise SystemExit('Titan evidence file differs from source')
    else: out.write_text(s,encoding='utf-8')
    print('18 Titan templates, 134 slots, 103 exact ItemCache IDs; no runtime activation')
