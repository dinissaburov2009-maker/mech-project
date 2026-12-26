"""Original captured enemy-only loadouts, including referenced deprecated records.
Never add the enemy-only IDs to loot, ADMIN or player progression pools.
"""
import base64,json,zlib,zipfile
from offline_catalog import catalog,decode,encode,SOURCE,native_ids

# Independently read original 2024 Insane boss max HP (Cywnzaxvo9Q).
# Only exact story/slot/name/base-PR rows approved for HP calibration.
# This is not a full stats-parity assertion; notably Dynamic Fuse H/E uncertain.
# Platinum Breaker HP is unchanged by +2; keep its runtime comparison-only.
INSANE_HP_SCOPE={
    '1:18:MEGA BREAKER':31,
    '1:41:ULTRA QUAKER':51,
    '3:6:ROASTER':58,
    '3:18:DYNAMIC FUSE':68,
    '3:29:ELECTRO BURN':79,
    '3:41:MOLTEN BEAST':88,
    '3:70:COMPLEX BATTALION':117,
    '3:81:HELL GATE':130,
}

FIELDS={'torso','leg','sideWeapon1','sideWeapon2','sideWeapon3','sideWeapon4','topWeapon1','topWeapon2',
        'drone','teleport','charge','harpoon','shield','perk',*(f'module{i}' for i in range(1,8))}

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
    private static const INSANE_HP_SCOPE:Object="""+json.dumps(INSANE_HP_SCOPE,separators=(',',':'))+""";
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
            var base:int=MechAdmin.campaignValue(6,story,location,mode);
            var key:String=story+":"+location+":"+row.name;
            var calibrated:Boolean=mode==2&&INSANE_HP_SCOPE.hasOwnProperty(key)&&int(INSANE_HP_SCOPE[key])==base;
            var power:int=base+(calibrated?0:2);
            for each(var field:String in FIELDS) {
                // Absent optional slots are undefined. Some AIR variants
                // coerce undefined to INT_MAX, not zero; test before casting.
                if (!row.hasOwnProperty(field) || row[field]==null) continue;
                var id:Number=Number(row[field]);
                if (!(id>0) || id>65535 || id!=Math.floor(id)) continue;
                if(!dm.itemsDB[id]) throw new Error("Missing captured boss item "+id);
                var selected:int=field=="perk" || (calibrated&&story==3&&field=="teleport") ? id : dm.singlePlayerM.getItemFromChainByPowerRating(id,power);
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
