"""Independent admin-exclusive fictional item; preserve the original ItemCache and loot pools."""
import base64, json, zlib
import offline_catalog as c
FIRST=60000
LAST=60090
ADMIN=[60000,60039,60040,60089,60090]
NAME="Triple Eclipse"

def lerp(a,b,t): return int(a+(b-a)*t+0.5)

def native_template():
    original=c.original()
    template=sorted((r for r in original.values() if r['fullName']=='Spartan Carnage'),
                    key=lambda r:(r['specialStatus'], r['displayLevel']))
    if len(template)!=91 or [(x['specialStatus'],x['displayLevel']) for x in template] != (
        [(3,i) for i in range(1,41)]+[(4,i) for i in range(1,51)]+[(10,1)]):
        raise ValueError('Native upgrade template changed')
    return template

def mirror_ids():
    """Exact same rarity/level original Spartan Carnage; strictly lighter."""
    rows,mapping,_=c.catalog()
    by={r["itemID"]:r for r in rows}
    result=[mapping[r["itemID"]] for r in native_template()]
    assert len(result)==91 and len(set(result))==91
    for i,r in enumerate(result):
        native=by[r]
        assert native["fullName"]=="Spartan Carnage" and native["type"]=="topWeapon"
        assert native["damageType"]==1 and 0<=native["weight"]<=69 and not native["isDeprecated"]
    return result

def records():
    template=native_template()
    assert set(range(FIRST,LAST+1)).isdisjoint(c.native_ids())
    assert set(range(FIRST,LAST+1)).isdisjoint(r['itemID'] for r in c.catalog()[0])
    rows=[]
    for i, t in enumerate(template):
        status,lv=t['specialStatus'],t['displayLevel']
        if status==3:
            dmin=lerp(150,200,(lv-1)/39);dmax=lerp(200,270,(lv-1)/39)
        elif status==4:
            dmin=lerp(205,290,(lv-1)/49);dmax=lerp(275,385,(lv-1)/49)
        else:
            dmin,dmax=350,490
        r=t.copy()
        r.update(itemID=FIRST+i, chainID=FIRST, upgradeToItemID=FIRST+i+1 if i<90 else -1,
                 fullName=NAME, finalSortID=FIRST+i, _grp='topTripleEclipse'+('D' if status==3 else 'E'),
                 animation='tripleEclipseBeam', damageBase=dmin,damageAddon=dmax-dmin,
                 # Native rangeBase counts excluded near steps; displayed min=base+1.
                 weight=69,damageType=1,rangeBase=2,rangeAddon=4,costHeat=55,costEnergy=35,
                 uses=2,resist1=12,isInShop=False,isDeprecated=False)
        rows.append(r)
    return rows

def generate():
    data=base64.b64encode(zlib.compress(c.encode(records()),9)).decode('ascii')
    return '''package {
import flash.utils.getDefinitionByName;
import com.supermechs.itemsLibrary2.topTripleEclipseD;
import com.supermechs.itemsLibrary2.topTripleEclipseE;
import com.supermechs.itemsLibrary2.topTripleEclipseD_mask;
import com.supermechs.itemsLibrary2.topTripleEclipseE_mask;
public class TripleEclipse {
    public static function isCustom(id:int):Boolean { return id>=60000 && id<=60090; }
    public static function admin(id:int):Boolean { return [60000,60039,60040,60089,60090].indexOf(id)>=0; }
    // This table is only for the locally generated mirror opponent, not loot or ghosts.
    private static const MIRROR_IDS:Array=''' + json.dumps(mirror_ids(),separators=(',',':')) + ''';
    public static function localMirrorSubstitute(dm:Object,id:int):int {
        if(!isCustom(id)) return id;
        var replacement:int=MIRROR_IDS[id-60000];
        var player:Object=dm.itemsDB[id], substitute:Object=dm.itemsDB[replacement];
        if(!player || !substitute || !OfflineCatalog.imported(replacement) || substitute.isDeprecated ||
           substitute.type!="topWeapon" || substitute.damageType!=1 || substitute.weight<0 || substitute.weight>player.weight ||
           substitute.specialStatus!=player.specialStatus || substitute.displayLevel!=player.displayLevel)
            throw Error("No suitable native mirror top weapon");
        return replacement;
    }
    public static function install(db:Object, animation:Object, forbidden:Object):void {
        // Explicit class references link both art variants into the main application's domain.
        var graphicsClasses:Array=[topTripleEclipseD,topTripleEclipseE,topTripleEclipseD_mask,topTripleEclipseE_mask];
        if(graphicsClasses.length!=4) throw new Error("Triple Eclipse artwork missing");
        var loaderType:Class=getDefinitionByName("net.battleMechsMulti.data.ItemDBLoader") as Class;
        var loader:Object=new loaderType('''+json.dumps(data)+''');
        while(!loader.process(1000)) {}
        var count:int=0;
        for each(var part:Object in loader.getResult()) {
            if(!isCustom(part.itemID) || db[part.itemID]!=null) throw new Error("Triple Eclipse ID collision");
            db[part.itemID]=part;
            forbidden[part.itemID]=true;
            count++;
        }
        if(count!=91) throw new Error("Triple Eclipse record count "+count);
        if(!animation.beamYellow2) throw new Error("Native beam animation unavailable");
        var copy:Object={};
        for(var field:String in animation.beamYellow2) copy[field]=animation.beamYellow2[field];
        // Existing shape string reused as a sentinel; native effects hook maps it back to straight.
        copy.effectShape="beamYellow2";
        copy.size=1;
        animation.tripleEclipseBeam=copy;
    }
    public static function removeFromOpponentPools(pools:Object):void {
        // Maintain native itemsByChainIDs, transform/boost and ascension untouched.
        var top:Object=pools["topWeapon"];
        if(!top) return;
        for each(var bucket:Array in top)
            for(var i:int=bucket.length-1;i>=0;i--)
                if(isCustom(bucket[i])) bucket.splice(i,1);
    }
    public static function bonusData(db:Object):Object {
        // Preserve the original value order and object references; no mutation.
        var result:Array=[];
        for each(var part:Object in db)
            if(!isCustom(part.itemID)) result.push(part);
        return result;
    }
}
}
'''
