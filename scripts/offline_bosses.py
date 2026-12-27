"""Original captured enemy-only loadouts, including referenced deprecated records.
Never add the enemy-only IDs to loot, ADMIN or player progression pools.
"""
import base64,csv,json,zlib,zipfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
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

def solo_fixed_stat_table():
    """Native fixed-capacity inputs, before the stock difficulty multiplier.

    Contemporary solo entry HUDs: 7 first-clear Normal, 7 Insane, BIGBOY
    Hard. Other Hard values are explicitly inferred from that boss's Insane
    capacity using the captured 1.5/2.0 multipliers; no weapon damage change.
    Native fixed_* inputs are uint, so an odd Insane observed maximum can
    differ by a single point; choose the lower of the equally near inputs.
    """
    def read(name):
        with (Path('data')/name).open(newline='') as f:
            return list(csv.DictReader(f))
    econ={(r['story'],r['chapter'],r['mission'],r['mode']):r
          for r in read('campaign_core_balance_review.csv') if r['boss']=='1'}
    insane=[r for r in read('original_21_bosses_insane_hud.csv') if r['story']=='0']
    normal=read('original_1v1_f2p_2025_hud.csv')+[
        r for r in read('original_2025_2020_additional_boss_hud.csv')
        if r['story']=='0' and r['difficulty']=='Normal_first_clear']
    hard=[r for r in read('original_2025_2020_additional_boss_hud.csv')
          if r['story']=='0' and r['difficulty']=='Hard']
    assert len(insane)==len(normal)==7 and len(hard)==1
    published={}
    def add(r,mode,kind,target=None):
        e=econ['0',r['chapter'],r['mission'],('Normal','Hard','Insane')[mode]]
        scale=Decimal(e['difficulty_multiplier'])
        actual=[int(r[k]) for k in ('max_hp','max_energy','max_heat')]
        if target is not None:actual=target
        def rounded(n):return int((Decimal(n)*scale).quantize(Decimal(1),rounding=ROUND_HALF_UP))
        base=[min(range(max(1,int(Decimal(v)/scale)-2),int(Decimal(v)/scale)+4),
                  key=lambda n:(abs(rounded(n)-v),n)) for v in actual]
        applied=[rounded(n) for n in base]
        assert max(abs(a-b) for a,b in zip(applied,actual))<=1
        # Resist1 = physical, resist2 = heat, resist3 = energy. Do not scale.
        shield=[int(r[k]) for k in ('physical_resistance','heat_resistance','energy_resistance')]
        key=f"0:{e['location']}:{mode}:{r['display_name']}"
        published[key]=[int(e['enemy_rating']),float(scale),*base,*shield,kind,actual,applied]
    for r in normal:add(r,0,'observed_first_clear')
    for r in insane:
        add(r,2,'observed')
        if r['display_name']=='BIGBOY':continue
        # Hard is computed from exactly the same pre-difficulty capacities.
        slot=econ['0',r['chapter'],r['mission'],'Insane']['location']
        base=published[f"0:{slot}:2:{r['display_name']}"][2:5]
        inferred=[int((Decimal(n)*Decimal('1.5')).quantize(Decimal(1),rounding=ROUND_HALF_UP)) for n in base]
        add(r,1,'inferred_from_insane',inferred)
    add(hard[0],1,'observed')
    assert len(published)==21
    return published


def team_fixed_stat_table():
    """Boss groups: two identical observed guide HUDs per named boss.
    Third member is copied from identical template by existing local team code.
    Only mode-evidenced 2024 Insane and 2025 first-clear Normal values are
    direct; Hard and otherwise unobserved first-clear Normal derive from
    the captured per-mission multiplier and the same Insane base capacities.
    """
    def read(name):
        with (Path('data')/name).open(newline='') as f:
            return list(csv.DictReader(f))
    econ={(r['story'],r['chapter'],r['mission'],r['mode']):r
          for r in read('campaign_core_balance_review.csv') if r['boss']=='1'}
    insane=[r for r in read('original_21_bosses_insane_hud.csv') if r['story'] in ('1','3')]
    normal=[r for r in read('original_2025_2020_additional_boss_hud.csv')
            if r['story']=='1' and r['difficulty']=='Normal_first_clear']
    assert len(insane)==14 and len(normal)==2
    guides=read('original_2v2_video_hud.csv')+read('original_3v3_video_hud.csv')
    statkeys=('max_hp','max_energy','max_heat','physical_resistance','heat_resistance','energy_resistance')
    out={}
    import math
    def add(r,mode,kind,target=None,prebase=None):
        e=econ[r['story'],r['chapter'],r['mission'],('Normal','Hard','Insane')[mode]]
        scale=Decimal(e['difficulty_multiplier'])
        actual=[int(r[k]) for k in statkeys[:3]] if target is None else target
        def rounded(n):return math.floor(n*float(scale)+0.5)
        base=prebase if prebase is not None else [min(range(max(1,int(Decimal(v)/scale)-2),int(Decimal(v)/scale)+4),
                  key=lambda n:(abs(rounded(n)-v),n)) for v in actual]
        applied=[rounded(n) for n in base]
        assert max(abs(a-b) for a,b in zip(applied,actual))<=1
        shields=[int(r[k]) for k in statkeys[3:]]
        key=f"{r['story']}:{e['location']}:{mode}:{r['display_name']}"
        out[key]=[int(e['enemy_rating']),float(scale),*base,*shields,kind,actual,applied]
        return out[key]
    for r in insane:
        pair=[g for g in guides if g['story']==r['story'] and g['chapter']==r['chapter']
              and g['mission']==r['mission'] and g['display_name']==r['display_name']]
        assert len(pair)==2 and {g['panel'] for g in pair}=={'1','2'}
        assert all(pair[0][k]==pair[1][k] for k in statkeys)
        vals=add(r,2,'observed_insane')
        inferred=[int((Decimal(n)*Decimal('1.5')).quantize(Decimal(1),rounding=ROUND_HALF_UP)) for n in vals[2:5]]
        add(r,1,'inferred_from_insane',inferred,vals[2:5])
        normal_key=(r['story'],r['display_name'])
        if normal_key not in {(x['story'],x['display_name']) for x in normal}:
            e=econ[r['story'],r['chapter'],r['mission'],'Normal']
            normscale=Decimal(e['difficulty_multiplier'])
            inferred_normal=[math.floor(n*float(normscale)+0.5) for n in vals[2:5]]
            add(r,0,'inferred_normal_from_insane',inferred_normal,vals[2:5])
    for r in normal:add(r,0,'observed_first_clear')
    assert len(out)==42
    return out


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
    private static const SOLO_FIXED:Object="""+json.dumps(solo_fixed_stat_table(),separators=(',',':'))+""";
    private static const TEAM_FIXED:Object="""+json.dumps(team_fixed_stat_table(),separators=(',',':'))+""";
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
    // Native BMScreenBattle applies these fields before its original
    // difficulty multiplier, so damage/regen, equipment and save flow
    // stay native. Solo only: team members have not all been independently
    // identified, and native boss fields would apply to every team member.
    private static function fixedSolo(dm:Object,result:Object,story:int,location:int,name:String,mode:int):void {
        try {
            if(story!=0 || !dm || dm.player1PlayerID!=dm.LOCAL_PLAYER_ID ||
               dm.guestSharedObject==null || dm.myProfile==null || dm.raidData==null ||
               dm.raidData.isRaidInProgress() || dm.battleType!="mission" ||
               dm.battleSubType!="boss" || dm.battleMechsPerPlayer!=1 ||
               dm.computerMechStructures!=null || dm.myProfile.currentStoryID!=story ||
               dm.myProfile.currentMissionSlot!=location || dm.myProfile.currentMissionMode!=mode)return;
            var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,location);
            if(!loc || loc.campaignID!=location || loc.bossID!=name)return;
            var rule:Array=SOLO_FIXED[story+":"+location+":"+mode+":"+name];
            if(!rule || MechAdmin.campaignValue(6,story,location,mode)!=rule[0] ||
               MechAdmin.campaignValue(7,story,location,mode)!=rule[1])return;
            if(!isNaN(dm.computerDifficultyMultiplier) && dm.computerDifficultyMultiplier!=rule[1])return;
            if(mode==0 && dm.singlePlayerM.didCompleteSlot(story,location,mode))return;
            result.fixed_hp=rule[2];
            result.fixed_energyBase=rule[3];
            result.fixed_heatBase=rule[4];
            result.fixed_resist1=rule[5];
            result.fixed_resist2=rule[6];
            result.fixed_resist3=rule[7];
        } catch(e:Error) { trace("Local solo boss fixed stats fallback",e.message); }
    }
    // The full reference guide independently shows two identical named
    // boss panels per team mission; the local native boss template already
    // copies slot 1 to remaining slots. Unlike ordinary encounters, these
    // guarded boss groups may share fixed capacities without changing gear.
    private static function fixedTeam(dm:Object,result:Object,story:int,location:int,name:String,mode:int):void {
        try {
            if((story!=1 && story!=3) || !dm || dm.player1PlayerID!=dm.LOCAL_PLAYER_ID ||
               dm.guestSharedObject==null || dm.myProfile==null || dm.raidData==null ||
               dm.raidData.isRaidInProgress() || dm.battleType!="mission" ||
               dm.battleSubType!="boss" || dm.battleMechsPerPlayer!=(story==1?2:3) ||
               dm.computerMechStructures!=null || dm.myProfile.currentStoryID!=story ||
               dm.myProfile.currentMissionSlot!=location || dm.myProfile.currentMissionMode!=mode)return;
            var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,location);
            if(!loc || loc.campaignID!=location || loc.bossID!=name)return;
            var rule:Array=TEAM_FIXED[story+":"+location+":"+mode+":"+name];
            if(!rule || MechAdmin.campaignValue(6,story,location,mode)!=rule[0] ||
               MechAdmin.campaignValue(7,story,location,mode)!=rule[1])return;
            if(!isNaN(dm.computerDifficultyMultiplier) && dm.computerDifficultyMultiplier!=rule[1])return;
            if(mode==0 && dm.singlePlayerM.didCompleteSlot(story,location,mode))return;
            result.fixed_hp=rule[2];
            result.fixed_energyBase=rule[3];
            result.fixed_heatBase=rule[4];
            result.fixed_resist1=rule[5];
            result.fixed_resist2=rule[6];
            result.fixed_resist3=rule[7];
        } catch(e:Error) { trace("Local team boss fixed stats fallback",e.message); }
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
            fixedSolo(dm,result,story,location,String(row.name),mode);
            fixedTeam(dm,result,story,location,String(row.name),mode);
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
