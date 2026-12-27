"""Original captured enemy-only loadouts, including referenced deprecated records.
Never add the enemy-only IDs to loot, ADMIN or player progression pools.
"""
import base64,json,zlib,zipfile
from offline_catalog import catalog,decode,encode,SOURCE,native_ids

FIELDS={'torso','leg','sideWeapon1','sideWeapon2','sideWeapon3','sideWeapon4','topWeapon1','topWeapon2',
        'drone','teleport','charge','harpoon','shield','perk',*(f'module{i}' for i in range(1,8))}

# Evidence-scoped candidate: boss PR itself is unchanged in the captured
# campaign table. The previous generator adds 2 before selecting item records.
# Only remove that offset for these exact story/slot/name/mode/PR/scale rows.
# The 2024 Insane HUD diagnostic matches all three stats for 13 rows; the
# 2025 first-clear Normal HUD additionally corroborates two of those bosses.
# Every other boss and mode retain the preceding +2 behavior.
VERIFIED_POWER_CASES = (
    (0,53,2,"SABERTOOTH",32,2.0),
    (0,70,2,"SENIOR QUADS",43,2.0),
    (1,18,2,"MEGA BREAKER",31,2.0),
    (1,29,2,"META BLASTER",40,2.0),
    (1,41,2,"ULTRA QUAKER",51,2.0),
    (1,53,2,"HAVOC",65,2.0),
    (3,6,2,"ROASTER",58,2.0),
    (3,18,2,"DYNAMIC FUSE",68,2.0),
    (3,29,2,"ELECTRO BURN",79,2.0),
    (3,41,2,"MOLTEN BEAST",88,2.0),
    (3,53,2,"PLATINUM BREAKER",100,2.0),
    (3,70,2,"COMPLEX BATTALION",117,2.0),
    (3,81,2,"HELL GATE",130,2.0),
    (0,53,0,"SABERTOOTH",32,0.52),
    (0,70,0,"SENIOR QUADS",43,0.62),
)

def verified_power_table():
    return {f"{story}:{slot}:{mode}:{name}":[pr,scale]
            for story,slot,mode,name,pr,scale in VERIFIED_POWER_CASES}

def data():
    active,mapping,_=catalog()
    raw={x['itemID']:x for x in decode(zlib.decompress(SOURCE.read_bytes()))}
    with zipfile.ZipFile('reports/capture.zip') as archive:
        initial=json.loads(archive.read('original_capture_clean.json'))['initial']
    from campaign_event_capture import validated
    _,extra,_=validated(initial)
    captured=initial['missionBossData']
    if len(captured)!=58: raise ValueError('Original boss set changed')
    captured={**captured,**extra}
    if len(captured)!=60: raise ValueError('Event boss set changed')
    required=set();mapped={}
    for key,record in captured.items():
        if set(record)-FIELDS-{'name','color'} or not record['torso'] or not record['leg'] or record['name']!=key:
            raise ValueError(('Invalid captured boss',key))
        row=record.copy()
        for field in FIELDS & record.keys():
            value=record[field]
            if not value: continue
            if value not in raw: raise ValueError(('Missing original item',value))
            if value not in mapping: required.add(value)
            row[field]=mapping.get(value,value)
        mapped[key]=row
    support=[raw[k] for k in sorted(required)]
    if len(support)!=114 or required & (set(mapping.values())|native_ids()):
        raise ValueError('Enemy-only ID count or collision')
    if any(not x['isDeprecated'] or x['chainID']!=x['itemID'] or x['upgradeToItemID']>0 for x in support):
        raise ValueError('Unexpected enemy-only chain')
    return mapped,support

def generate():
    bosses,support=data()
    payload=base64.b64encode(zlib.compress(encode(support),9)).decode()
    print('Original boss loadouts:',len(bosses),'enemy-only exact records:',len(support))
    fields=json.dumps(sorted(FIELDS))
    return """package {
import flash.utils.getDefinitionByName;
public class OfflineBosses {
    private static const RECORDS:String="""+json.dumps(payload)+""";
    private static const CAPTURE:String="""+json.dumps(json.dumps(bosses,separators=(',',':')))+""";
    private static var bosses:Object;
    private static const FIELDS:Array="""+fields+""";
    private static const VERIFIED_POWER:Object="""+json.dumps(verified_power_table(),separators=(',',':'))+""";
    public static function install(db:Object):void {
        var L:Class=getDefinitionByName("net.battleMechsMulti.data.ItemDBLoader") as Class;
        var loader:Object=new L(RECORDS);
        while(!loader.process(1000)) {}
        var count:int=0;
        for each(var it:Object in loader.getResult()) {
            if(db[it.itemID]!=null || !it.isDeprecated) throw new Error("Enemy-only ID collision "+it.itemID);
            db[it.itemID]=it; count++;
        }
        if(count!="""+str(len(support))+""") throw new Error("Enemy-only count "+count);
    }
    private static function find(name:String):Object {
        if(!bosses) bosses=JSON.parse(CAPTURE);
        return bosses[name==null ? "RAMBOY" : name];
    }
    // Leave all unmatched cases, missing state, and raid/online paths on
    // the old selector. Normal evidence was recorded on first clear only;
    // completed (including replay-in-progress) Normal slots are untouched.
    private static function calibratedPower(dm:Object,story:int,location:int,name:String,mode:int):int {
        var base:Number=MechAdmin.campaignValue(6,story,location,mode);
        var fallback:int=base+2;
        try {
            var rule:Array=VERIFIED_POWER[story+":"+location+":"+mode+":"+name];
            if(!rule || base!=rule[0] ||
               MechAdmin.campaignValue(7,story,location,mode)!=rule[1])return fallback;
            if(!dm || dm.player1PlayerID!=dm.LOCAL_PLAYER_ID || dm.guestSharedObject==null ||
               dm.myProfile==null || dm.raidData==null || dm.raidData.isRaidInProgress())return fallback;
            var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,location);
            if(!loc || loc.campaignID!=location || loc.bossID!=name)return fallback;
            if(mode==0 && dm.singlePlayerM.didCompleteSlot(story,location,mode))return fallback;
            return int(base);
        } catch(e:Error) {
            trace("Local boss calibration fallback",e.message);
        }
        return fallback;
    }
    // Use real captured roles and the original chain-by-power selector. When data
    // is absent, return null to the original offline fallback (never invent stats).
    public static function boss(story:int,location:int,name:String,mode:int):Object {
        try {
            var row:Object=find(name);
            if(!row) return null;
            var D:Class=getDefinitionByName("net.battleMechsMulti.managers.BMDataManager") as Class;
            var dm:Object=Object(D).getInstance();
            var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.worldMap.BMWorldMapBossData") as Class;
            var result:Object=new C();
            result.setName(row.name);
            var power:int=MechAdmin.campaignValue(6,story,location,mode)+2;
            var statPower:int=calibratedPower(dm,story,location,String(row.name),mode);
            for each(var field:String in FIELDS) {
                // Absent optional slots are undefined. Some AIR variants
                // coerce undefined to INT_MAX, not zero; test before casting.
                if (!row.hasOwnProperty(field) || row[field]==null) continue;
                var id:Number=Number(row[field]);
                if (!(id>0) || id>65535 || id!=Math.floor(id)) continue;
                if(!dm.itemsDB[id]) throw new Error("Missing captured boss item "+id);
                // The evidence models only body/legs/modules. Keep the prior\n                // chain power for weapons, drones, and specials (no damage proof).\n                var statSlot:Boolean=field=="torso" || field=="leg" || field.indexOf("module")==0;\n                var selected:int=field=="perk" ? id : dm.singlePlayerM.getItemFromChainByPowerRating(id,statSlot?statPower:power);
                if(!dm.itemsDB[selected]) throw new Error("Missing selected boss item "+selected);
                result[field]=selected;
            }
            return result;
        } catch(e:Error) { trace("Local boss fallback",e.message); }
        return null;
    }
    public static function color(name:String):int {
        var row:Object=find(name);
        return row ? (row.color==null ? 0 : int(row.color)) : 21;
    }
}
}
"""
