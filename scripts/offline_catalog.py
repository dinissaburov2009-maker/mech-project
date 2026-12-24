"""Generate ADMIN variants from the pinned pack and bundled symbol index. No network."""
import csv
import json
import re
from pathlib import Path

TIERS = 'common rare epic legendary mythical divine'.split()
TYPES = dict(zip('TORSO LEGS SIDE_WEAPON TOP_WEAPON DRONE MODULE TELEPORTER CHARGE HOOK'.split(),
                 'torso leg sideWeapon topWeapon drone module teleport charge harpoon'.split()))
FIELDS = dict(zip('weight health eneCap eneReg heaCap heaCol phyRes expRes eleRes walk jump eneCost heaCost uses heaDmg eneDmg'.split(),
                  'weight HPBase energyBase energyAddon heatBase heatAddon resist1 resist2 resist3 stepsPerWalk stepsPerJump costEnergy costHeat uses damageHeat damageEnergy'.split()))


def variants():
    path = Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/data/LocalItemsDB.as')
    native = [json.loads('['+line+']') for line in re.findall(r'push\(new Array\((.*)\)\);', path.read_text())]
    with open('out/game/items/list.csv', encoding='utf-8-sig') as source:
        symbols = {i['name']:i['library'] for i in csv.DictReader(source) if i['picture']=='yes'}
    used = {i[0] for i in native}
    for item in json.loads(Path('data/items.json').read_text())['items']:
        name = item['name']
        typ = TYPES[item['type']]
        element = ['COMBINED','PHYSICAL','EXPLOSIVE','ELECTRIC'].index(item['element'])
        low, high = map('CRELMD'.index, item['transform_range'].split('-'))
        base = {}
        for rank in range(low, high+1):
            tier = TIERS[rank]
            base.update(item[tier])
            if name=='Rusty Cyber Armor' and 'weight' not in base:
                base['weight']=item['max_mythical']['weight']
            stats = {**base, **item.get('max_'+tier,{})}
            num = 40000 + item['id']*8 + rank
            if num in used or num>=65536 or not stats.get('weight'):
                raise ValueError((name,tier,num,stats))
            used.add(num)
            # Never assume that Workshop IDs are native IDs. Only bind existing SWF symbols.
            lib = 1 if typ in ('leg','torso','drone') else 2 if typ.endswith('Weapon') else 3
            matches = [r for r in native if r[38]==name and r[2]==typ and r[31]==rank]
            roots = dict(torso={1:'torso62',2:'torso61',3:'torso60'},leg={1:'leg74',2:'leg60',3:'leg62'},
                         module={0:'module_HP1',1:'module_HP1',2:'module_heat101',3:'module_energy101'})
            e = str(element)
            options = dict(drone=['superDroneBasic'+e,'droneBasic'+e],
                           sideWeapon=['sideSuperMachineGun1','sideMachineGun1','machineGun3'] if element==1 else ['sideSuperBlaster'+e,'sideBlaster'+e],
                           topWeapon=['topRocketLauncher'+e,'topBeam'+e,'rocketLauncher22'],
                           teleport=['superTeleportBase3','teleportBase3','teleport1'],
                           harpoon=['superHarpoonBase'+e,'harpoonBase'+e],
                           charge=['chargeHighDamage1','chargeBase1'] if name.startswith('Superb') else ['chargeBase1'])
            families = [re.sub('[A-E]$','',r[19]) for r in native if r[38]==name and r[2]==typ]
            families += [roots[typ][element]] if typ in roots else options[typ]
            candidates = [r[19] for r in matches]
            candidates += [root+suffix for suffix in dict.fromkeys(['ABCDEE'[rank],'C','A','E','']) for root in families]
            grp = next((g for g in candidates if symbols.get(g)=='itemsLibrary'+str(lib)),None)
            if not grp:
                raise ValueError((name,tier,candidates))
            direct = any(r[19]==grp for r in matches)
            subtype = ['','physical','explosive','electric'][element] if typ.endswith('Weapon') else typ
            if typ=='module':
                subtype = 'armor' if stats.get('health') else 'energyHeat'
            anim = dict(leg='stomp'+e,sideWeapon=['','bullet1','heat1','laser1'][element],
                        topWeapon='rocketBarrage1',drone='laser1' if element==3 else 'heat1').get(typ,'')
            lo,hi = stats.get(['','phyDmg','expDmg','eleDmg'][element],[0,0])
            first,last = stats.get('range',[1,1] if typ=='leg' else [0,0])
            if hi<lo or last<first:
                raise ValueError((name,tier,stats))
            row = dict(itemID=num,fullName=name,type=typ,subType=subtype,grp=grp,animation=anim,
                       sortID=num,finalSortID=num,chainID=num,damageType=element,
                       specialStatus=[0,1,2,3,4,10][rank],displayLevel=[10,20,30,40,50,1][rank] if 'max_'+tier in item else 1,
                       level=1,damageBase=lo,damageAddon=hi-lo,rangeBase=first,rangeAddon=last-first,
                       push=stats.get('push',0)-stats.get('pull',0),
                       **{field:stats.get(key,0) for key,field in FIELDS.items()})
            yield row, direct, tier, base.copy(), stats


def generate():
    data = list(variants())
    rows = [list(row.values())+[direct] for row,direct,*_ in data]
    print('ADMIN catalog:',len(rows),'tiers for',len(set(r[1] for r in rows)),'items')
    fields = list(data[0][0])
    chunks = [json.dumps(json.dumps(rows[i:i+50], separators=(',',':'))) for i in range(0,len(rows),50)]
    return """package {
import flash.utils.getDefinitionByName;
public class OfflineCatalog {
    private static var known:Object={};
    public static function has(id:int):Boolean { return known.hasOwnProperty(String(id)); }
    public static function exact(id:int):Boolean { return known[id]===true; }
    public static function install(db:Object):void {
        var itemClass:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMItemData") as Class;
        var keys:Array="""+json.dumps(fields)+""";
        for each (var chunk:String in ["""+','.join(chunks)+"""]) {
            for each (var row:Array in JSON.parse(chunk)) {
                var part:Object=new itemClass();
                part.initialize();
                for (var i:int=0;i<keys.length;i++) part[keys[i]]=row[i];
                db[part.itemID]=part;
                known[part.itemID]=row[keys.length];
            }
        }
    }
}
}
"""
