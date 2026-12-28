"""Read-only full-catalog regression against exact original records and remap."""
from pathlib import Path
import json,sys,zlib,collections
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import titan_original_loadout_catalog as t
from offline_catalog import SOURCE,decode,catalog,drop_pools
checks=0
def check(v):
    global checks
    assert v
    checks+=1

j=t.build();check(t.serialize(j)==(ROOT/'data/original_titan_loadout_catalog.json').read_text(encoding='utf-8'))
check(not j['runtimeActivated'] and not j['rotationVerified'] and not j['rewardFormulaVerified'])
check(len(j['templates'])==18 and len(j['items'])==103)
r=json.loads((ROOT/'original_server_data.json').read_text(encoding='utf-8-sig'))
raw={x['itemID']:x for x in decode(zlib.decompress(SOURCE.read_bytes()))}
active,mapping,admin=catalog(); runtime_ids={x['itemID'] for x in active}
free,premium,factory=drop_pools(active); reward_ids=set(free+premium+sum(factory[1:],[]))
counts=collections.Counter()
for key,boss in j['templates'].items():
    source=r['missionBossData'][key]
    check({s['field']:s['originalID'] for s in boss['slots']}=={k:v for k,v in source.items() if k not in ('name','color') and v})
    check(len({s['field'] for s in boss['slots']})==len(boss['slots']))
    counts[boss['element']]+=1
    check([s['field'] for s in boss['slots']][:2]==['torso','leg'])
    for slot in boss['slots']:
        ident=slot['originalID']; record=raw[ident]; item=j['items'][str(ident)]
        check(slot['type']==record['type']==item['type']);check(slot['runtimeID']==item['runtimeID'])
        check(slot['runtimeID']==mapping.get(ident,ident));check(item['stats']=={k:record[k] for k in t.STATS})
        check(item['name']==record['fullName'] and item['group']==record['_grp'] and item['animation']==record['animation'])
        if item['enemyOnly']:
            check(record['isDeprecated'] and record['chainID']==ident and record['upgradeToItemID']<=0)
            check(ident not in set(admin)|runtime_ids|reward_ids)
        else:
            check(ident==15150 and slot['runtimeID']==40356 and slot['field']=='harpoon')
    if key=='CLAN BOSS ENERGY 3':
        check(boss['observedPreview']['level']==7 and boss['observedPreview']['maxHP']==753000 and boss['observedPreview']['ticketsRequired']==3000)
        check([[s['runtimeID'],s['type'],s['slot']] for s in boss['slots']]==[[28275,'torso',0],[28272,'leg',0],[28264,'sideWeapon',1],[28263,'sideWeapon',2],[28259,'sideWeapon',4],[28260,'topWeapon',2],[28269,'charge',0]])
    else:check(boss['observedPreview'] is None)
check(counts=={'PHYS':6,'HEAT':6,'ENERGY':6});check(sum(len(b['slots']) for b in j['templates'].values())==134)
check(sum(item['enemyOnly'] for item in j['items'].values())==102)
check(int(r['generalSettings']['clanBossCoinsToGoldRewardMultiplier'])==j['evidence']['goldPerClanCoin']==200)
check(j['evidence']['goldConversionOnly']);check(j['evidence']['observedPreviewCount']==1)
native=ROOT/'extracted/bmmClientCC/scripts/net/battleMechsMulti'
profile=(native/'mobiles/BMPlayerProfile.as').read_text();menu=(native/'screens/clan/BMScreenClanMenu.as').read_text();leader=(native/'screens/clan/BMScreenClanBoss.as').read_text();member=(native/'data/BMClanMemberData.as').read_text()
check('return this.clanBossTickets >= this.clanBossData.ticketsRequired;' in profile)
check('return this.clanBossData.hpMax;' in profile and 'return this.clan_bossHP;' in profile)
check('this.clan_bossCoinsToCollect = 0;' in profile)
check('this.clan_bossCoinsToCollect * _loc1_' in profile)
check('this.clanPointsWinPrize = param1.clanPointsWinPrize' in member and 'this.clanPointsLosePrize = param1.clanPointsLosePrize' in member)
check('_loc15_ = _loc14_.clanPointsWinPrize;' in leader and 'if(dataM.myProfile.clan_bossHP > 0)' in leader and '_loc15_ = _loc14_.clanPointsLosePrize;' in leader)
check('Math.ceil(_loc15_ * this.clanBossCoinsToGoldRewardMultiplier)' in leader)
check('sortOn(["prize_clanCoins","damage"]' in leader)
check('var _loc4_:uint = 0;' in menu and 'remoteM.socketM.clan_collectClanBossCoins()' in menu)
print('PASS',checks,'original Titan loadout, stat, ID remap, item isolation and unknown-preview checks. No battle activation.')
