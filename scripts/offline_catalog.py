"""Install the original ItemCache records, with stable offline IDs.

The payload is the exact compressed itemsDB string from ItemCache.sol
(cache version 538ef3, code version 14). No player data or network access.
CSV is the verified v37-name/type/rarity-to-original-ID crosswalk.
"""
import base64
import csv
import hashlib
import json
import re
import struct
import zlib
from pathlib import Path

SOURCE = Path('data/ItemCache-records.zlib')
CROSSWALK = Path('data/ItemCache-v37.csv')
CLIENT = Path('extracted/bmmClientCC/scripts/net/battleMechsMulti')
TIERS = 'common rare epic legendary mythical divine'.split()
RUSSIAN = 'Обычная Редкая Эпическая Легендарная Мифическая Божественная'.split()
STATUSES = (0, 1, 2, 3, 4, 10)
TYPES = dict(zip('TORSO LEGS SIDE_WEAPON TOP_WEAPON DRONE MODULE TELEPORTER CHARGE HOOK'.split(),
                 'torso leg sideWeapon topWeapon drone module teleport charge harpoon'.split()))


def schema():
    # The original client is the authority on field order and signedness.
    source = (CLIENT / 'mobiles/BMItemData.as').read_text()
    reader = source.split('public function readExternal', 1)[1].split('public function isMaxLevel', 1)[0]
    fields = re.findall(r'this\.(\w+) = (?:this\.(readString)\(param1\)|param1\.(readInt|readBoolean)\(\));', reader)
    result = [(key, a or b) for key, a, b in fields]
    if len(result) != 58 or result[0] != ('itemID', 'readInt') or result[-1] != ('contentPackID', 'readInt'):
        raise ValueError('BMItemData external format changed')
    return result


def decode(raw):
    fields = schema()
    position = 0
    rows = []
    while position < len(raw):
        row = {}
        for key, kind in fields:
            if kind == 'readInt':
                row[key], = struct.unpack_from('>i', raw, position)
                position += 4
            elif kind == 'readBoolean':
                if raw[position] not in (0, 1):
                    raise ValueError('Invalid Boolean')
                row[key] = bool(raw[position])
                position += 1
            else:
                size, = struct.unpack_from('>H', raw, position)
                position += 2
                row[key] = raw[position:position + size].decode('utf-8')
                position += size
        rows.append(row)
    if position != len(raw):
        raise ValueError('Truncated item record')
    return rows


def encode(rows):
    fields = schema()
    data = bytearray()
    for row in rows:
        for key, kind in fields:
            value = row[key]
            if kind == 'readInt':
                data.extend(struct.pack('>i', value))
            elif kind == 'readBoolean':
                data.append(int(value))
            else:
                value = value.encode('utf-8')
                data.extend(struct.pack('>H', len(value)))
                data.extend(value)
    return bytes(data)


def original():
    payload = SOURCE.read_bytes()
    if hashlib.sha256(payload).hexdigest() != 'af2b0ed305df455e489dd5353d4941c9cac44004d858ef883f6c5cb011674bd8':
        raise ValueError('Unexpected original ItemCache payload')
    raw = zlib.decompress(payload)
    rows = decode(raw)
    if len(rows) != 36269 or len({r['itemID'] for r in rows}) != len(rows) or encode(rows) != raw:
        raise ValueError('ItemCache format or coverage changed')
    return {r['itemID']: r for r in rows if not r['isDeprecated']}


def native_ids():
    source = (CLIENT / 'data/LocalItemsDB.as').read_text()
    return {json.loads('[' + line + ']')[0] for line in re.findall(r'push\(new Array\((.*)\)\);', source)}


def v37_ids():
    # Frozen once from the v37 pack; independent of future web data edits.
    rows = json.loads(Path('data/ItemCache-v37-ids.json').read_text())
    result = {(name, typ, status): ident for name, typ, status, ident in rows}
    if len(result) != 735 or len(set(result.values())) != 735:
        raise ValueError('v37 compatibility mapping changed')
    return result


def catalog():
    """Return records, original-to-offline ID map and ADMIN max-tier IDs."""
    active = original()
    native = native_ids()
    previous = v37_ids()
    with CROSSWALK.open(encoding='utf-8-sig', newline='') as source:
        compared = list(csv.DictReader(source, delimiter=';'))
    # Determine maxima independently of the CSV, by chain and rarity.
    maxima = {}
    for row in active.values():
        if row['type'] not in TYPES.values():
            continue
        key = (row['chainID'], row['specialStatus'])
        if key not in maxima or row['displayLevel'] > maxima[key]['displayLevel']:
            maxima[key] = row
    if len(active) != 25261 or len(maxima) != 878:
        raise ValueError('Unexpected original active catalog coverage')
    max_ids = {row['itemID'] for row in maxima.values()}
    mapping = {}
    seen_old = set()
    seen_original = set()
    for entry in compared:
        ident = int(entry['ID на максимуме'])
        row = active[ident]
        status = STATUSES[RUSSIAN.index(entry['Редкость'])]
        if (ident not in max_ids or ident in seen_original or row['fullName'] != entry['Имя в кэше']
            or row['type'] != entry['Тип'] or row['specialStatus'] != status
            or row['chainID'] != int(entry['Цепочка']) or row['_grp'] != entry['Графика в кэше']
            or row['animation'] != entry['Анимация в кэше']
            or row['upgradeToItemID'] != int(entry['Следующий ID (-1 конец)'])):
            raise ValueError(('crosswalk mismatch', entry))
        seen_original.add(ident)
        if entry['Имя v37']:
            key = (entry['Имя v37'], row['type'], status)
            mapping[ident] = previous[key]
            seen_old.add(key)
    if seen_original != max_ids or seen_old != previous.keys() or len(previous) != 735:
        raise ValueError('Crosswalk does not preserve all v37 IDs')
    # Never overwrite native tutorial/campaign/inventory IDs, even if the
    # modern server used the same number for something completely different.
    for index, ident in enumerate(sorted(set(active) & native - mapping.keys())):
        mapping[ident] = 50000 + index
    for ident in active:
        mapping.setdefault(ident, ident)
    if len(set(mapping.values())) != len(active) or set(mapping.values()) & native or max(mapping.values()) >= 65536:
        raise ValueError('Offline ID collision or overflow')
    records = []
    for ident, original_row in active.items():
        row = original_row.copy()
        row['itemID'] = mapping[ident]
        row['chainID'] = mapping[row['chainID']]
        if row['upgradeToItemID'] > 0:
            row['upgradeToItemID'] = mapping[row['upgradeToItemID']]
        records.append(row)
    return records, mapping, {mapping[i] for i in max_ids}


# Initial tier records only. One per chain and rarity, never all upgrade levels.
# The factory descriptions and recorded recipe IDs define categories. Server
# weights are NOT in ItemCache; callers use the local evidence-calibrated CDF.
BODY = {'torso', 'leg'}
WEAPON = {'sideWeapon', 'topWeapon'}
SPECIAL = {'drone', 'module', 'teleport', 'charge', 'harpoon'}
EQUIPMENT = BODY | WEAPON | SPECIAL


def drop_pools(rows):
    starts = [r for r in rows if r['displayLevel'] == 1 and not r['isDeprecated']]
    equip = [r for r in starts if r['type'] in EQUIPMENT]
    if len({(r['chainID'],r['specialStatus']) for r in equip}) != len(equip):
        raise ValueError('Duplicate initial tier in loot catalog')
    def select(tiers, types=EQUIPMENT):
        return sorted(r['itemID'] for r in equip if r['specialStatus'] in tiers and r['type'] in types)
    free, premium = select({0,1}), select({2,3})
    # Recipes 4/8 don't specify rarity: retain the common-tier rule. Recipe
    # 14 has independent player reports of a chance at Rare. Recipe 15
    # produces Common/Rare Power Units; Epic/Legendary kits remain rewards.
    groups = {
        1:({0},EQUIPMENT), 2:({0,1},EQUIPMENT), 3:({0},EQUIPMENT),
        4:({0},EQUIPMENT), 5:({0},BODY), 6:({0},WEAPON), 7:({0},SPECIAL),
        8:({0},EQUIPMENT), 9:({1},EQUIPMENT), 10:({1,2},EQUIPMENT),
        11:({1},BODY), 12:({1},WEAPON), 13:({1},SPECIAL), 14:({0,1},EQUIPMENT),
        16:({2},EQUIPMENT), 17:({2},BODY), 18:({2},WEAPON), 19:({2},SPECIAL),
        20:({2,3},EQUIPMENT),
    }
    factory = {recipe:select(tiers, types) for recipe,(tiers,types) in groups.items()}
    factory[15] = sorted(r['itemID'] for r in starts if r['type']=='kit' and r['subType']=='power'
                         and r['specialStatus'] in (0,1))
    if not free or not premium or len(factory)!=20 or any(not v for v in factory.values()):
        raise ValueError('Missing original loot pool')
    return free, premium, [None]+[factory[i] for i in range(1,21)]


def customization_records(rows):
    # The original cache flags these legacy-looking records explicitly FOR
    # SALE. Unlike ordinary equipment, every captured paint kit is marked
    # deprecated, but the native Customize filter checks isInShop, not that
    # bit. Preserve exact IDs, prices, art and deprecated flag. Do not revive
    # other old items, enemy-only perks, or inject these into loot/ADMIN.
    source = decode(zlib.decompress(SOURCE.read_bytes()))
    colors = [r for r in source if r['type'] == 'kit' and
              r['subType'] == 'color' and r['isInShop']]
    expected = {904,906,907,908,910,911,912,913,*range(26946,26956)}
    assert {r['itemID'] for r in colors} == expected
    assert all(r['isDeprecated'] and r['chainID']==r['itemID'] and
               r['upgradeToItemID']<=0 for r in colors)
    assert not expected & (native_ids() | {r['itemID'] for r in rows})
    return colors

def generate():
    rows, mapping, admin = catalog()
    free, premium, factory = drop_pools(rows)
    weights = json.loads(Path('data/offline_drop_weights.json').read_text())
    box_rate, pack_rate = weights['premium_box_legendary'], weights['premium_pack_legendary']
    if not all(type(v) in (int,float) and 0 <= v <= 1 for v in (box_rate,pack_rate)):
        raise ValueError('Invalid local estimate')
    tiers = {r['itemID']: r['specialStatus'] for r in rows}
    epic = [i for i in premium if tiers[i] == 2]
    legendary = [i for i in premium if tiers[i] == 3]
    common = [i for i in free if tiers[i] == 0]
    rare = [i for i in free if tiers[i] == 1]
    assert len(epic)==138 and len(legendary)==217
    from loot_balance_model import runtime_tables, factory_runtime_tables, CDF_SCALE, FREE_EPIC_SHARE
    loot_weights = runtime_tables(rows)
    factory_weights = factory_runtime_tables(rows)

    print("Original loot pools:",len(free),"free;",len(premium),"premium; factory", [len(p) for p in factory[1:]])
    colors = customization_records(rows)
    installed = rows + colors
    encoded = base64.b64encode(zlib.compress(encode(installed), 9)).decode('ascii')
    chunks = [encoded[i:i+16000] for i in range(0, len(encoded), 16000)]
    print('Original ItemCache:',len(rows),'active levels;',len(admin),'ADMIN variants;',sum(k!=v for k,v in mapping.items()),'remapped IDs')
    # Use the client's own ItemDBLoader / BMItemData deserializer, not a
    # hand-written conversion of the stats. No runtime access to .sol.
    return """package {
import flash.utils.getDefinitionByName;
public class OfflineCatalog {
    private static var all:Object={};
    private static var maxima:Object={};
    public static function has(id:int):Boolean { return maxima.hasOwnProperty(String(id)); }
    public static function imported(id:int):Boolean { return all.hasOwnProperty(String(id)); }
    // Native starter IDs remain valid for existing local profiles, but do not enter loot.
    private static const NATIVE:Array="""+json.dumps(sorted(native_ids()))+""";
    public static function nativeItem(id:int):Boolean { return NATIVE.indexOf(id)>=0; }
    private static const FREE:Array="""+json.dumps(free)+""";
    private static const PREMIUM:Array="""+json.dumps(premium)+""";
    private static const COMMON:Array="""+json.dumps(common)+""";
    private static const RARE:Array="""+json.dumps(rare)+""";
    private static const EPIC:Array="""+json.dumps(epic)+""";
    private static const LEGENDARY:Array="""+json.dumps(legendary)+""";
    private static const BOX_LEGENDARY:Number="""+json.dumps(box_rate)+""";
    private static const PACK_LEGENDARY:Number="""+json.dumps(pack_rate)+""";
    // Evidence-calibrated item-specific local weights, not server odds.
    // Exact eligible initial tier IDs; integer cumulative mass per pool.
    private static const LOOT_WEIGHTS:Object="""+json.dumps(loot_weights,separators=(',',':'))+""";
    private static const LOOT_SCALE:int="""+str(CDF_SCALE)+""";
    private static const FREE_COMMON:Number="""+json.dumps((1-FREE_EPIC_SHARE)*len(common)/len(free))+""";
    private static const FREE_RARE_END:Number="""+json.dumps(1-FREE_EPIC_SHARE)+""";
    private static function weightedPick(key:String,roll:Number):int {
        var a:Array=LOOT_WEIGHTS[key] as Array;
        if(!a||a.length<2)throw Error("Unknown local loot pool "+key);
        var n:int=int(a.length/2),lo:int=0,hi:int=n-1;
        var target:int=Math.max(0,Math.min(LOOT_SCALE-1,int(roll*LOOT_SCALE)));
        while(lo<hi){var mid:int=int((lo+hi)/2);if(target<int(a[2*mid+1]))hi=mid;else lo=mid+1;}
        return int(a[2*lo]);
    }

    public static function boxPick(free:Boolean,pack:Boolean,rarityRoll:Number,itemRoll:Number):int {
        var pool:Array=free?(rarityRoll<FREE_COMMON?COMMON:rarityRoll<FREE_RARE_END?RARE:EPIC):rarityRoll<(pack?PACK_LEGENDARY:BOX_LEGENDARY)?LEGENDARY:EPIC;
        return weightedPick(free?(pool===COMMON?"free0":pool===RARE?"free1":"free2"):(pool===LEGENDARY?"premium3":"premium2"),itemRoll);
    }
    // Season prize equipment starts use the same validated pools. Keep relics
    // separate from equipment and use actual native imported ascension IDs.
    private static const SEASON:Array="""+json.dumps([factory[1],factory[9],epic,legendary])+""";
    private static const RELICS:Array="""+json.dumps([next(r['itemID'] for r in rows if r['type']=='kit' and r['subType']=='ascension' and r['specialStatus']==tier) for tier in range(4)])+""";
    public static function seasonPick(tier:int,roll:Number):int {
        if(tier<0||tier>3)throw Error("Unknown season rarity");return weightedPick("season"+tier,roll);
    }
    public static function relicPick(tier:int):int {return RELICS[tier];}
    public static function campaignMixPick(rarityRoll:Number,itemRoll:Number):int {
        var pool:Array=rarityRoll<0.725?COMMON:rarityRoll<0.985?RARE:EPIC;
        return weightedPick(pool===COMMON?"mix0":pool===RARE?"mix1":"mix2",itemRoll);
    }
    public static function campaignMixContains(id:int):Boolean {
        return COMMON.indexOf(id)>=0||RARE.indexOf(id)>=0||EPIC.indexOf(id)>=0;
    }
    // 2021 player study of 120 boxes, per-item combined-source sample.
    // These are estimates; independent cards are a local approximation.
    public static function campaignFortunePick(rarityRoll:Number,itemRoll:Number):int {
        var pool:Array=rarityRoll<0.053?COMMON:rarityRoll<0.683?RARE:rarityRoll<0.963?EPIC:LEGENDARY;
        return weightedPick(pool===COMMON?"fortune0":pool===RARE?"fortune1":pool===EPIC?"fortune2":"fortune3",itemRoll);
    }
    // Captured ID6 description advertises a special Vandal Rage chance.
    // Preserve the local 15% Legendary model; an explicitly estimated 3%
    // of Epic draws are Vandal Rage (original Epic L1 ID25656).
    public static function chapterRewardPick(box:int,rarityRoll:Number,itemRoll:Number,specialRoll:Number):int {
        if(box==6&&rarityRoll>=BOX_LEGENDARY&&specialRoll<0.03&&EPIC.indexOf(25656)>=0)return 25656;
        if(box==9)return weightedPick("chapter3",itemRoll);
        return boxPick(false,box==5,rarityRoll,itemRoll);
    }
    public static function chapterRewardContains(id:int,legendaryOnly:Boolean):Boolean {
        return LEGENDARY.indexOf(id)>=0||(!legendaryOnly&&EPIC.indexOf(id)>=0);
    }
    public static function campaignFortuneContains(id:int):Boolean {
        return campaignMixContains(id)||LEGENDARY.indexOf(id)>=0;
    }

    private static const FACTORY:Array="""+json.dumps(factory)+""";
    public static function boxPool(free:Boolean):Array { return free ? FREE.concat(EPIC) : PREMIUM.concat(); }
    // Independent exact eligible per-recipe integer CDF; recipe #15 kits
    // are not included in the equipment score. Local design estimates.
    private static const FACTORY_WEIGHTS:Object="""+json.dumps(factory_weights,separators=(',',':'))+""";
    public static function factoryPick(recipe:int,roll:Number):int {
        if(recipe<1||recipe>=FACTORY.length) throw Error("Unknown factory recipe "+recipe);
        var a:Array=FACTORY_WEIGHTS[String(recipe)] as Array;
        if(!a||a.length<2)throw Error("Unknown weighted factory pool "+recipe);
        var n:int=int(a.length/2),lo:int=0,hi:int=n-1;
        var target:int=Math.max(0,Math.min(LOOT_SCALE-1,int(roll*LOOT_SCALE)));
        while(lo<hi){var mid:int=int((lo+hi)/2);if(target<int(a[2*mid+1]))hi=mid;else lo=mid+1;}
        return int(a[2*lo]);
    }
    public static function factoryPool(recipe:int):Array {
        if (recipe<1 || recipe>=FACTORY.length) throw new Error("Unknown factory recipe "+recipe);
        return FACTORY[recipe].concat();
    }
    public static function install(db:Object):void {
        var loaderClass:Class=getDefinitionByName("net.battleMechsMulti.data.ItemDBLoader") as Class;
        var loader:Object=new loaderClass([""" + ','.join(map(json.dumps,chunks)) + """].join(""));
        while (!loader.process(1000)) {}
        var count:int=0;
        for each (var part:Object in loader.getResult()) {
            if (db[part.itemID]!=null) throw new Error("Offline ItemCache ID collision "+part.itemID);
            db[part.itemID]=part;
            if (!part.isDeprecated) all[part.itemID]=true;
            count++;
        }
        if (count!="""+str(len(installed))+""") throw new Error("Offline ItemCache count "+count);
        for each (var id:int in """+json.dumps(sorted(admin))+""") maxima[id]=true;
    }
}
}
"""
