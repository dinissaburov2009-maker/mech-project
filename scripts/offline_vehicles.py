"""Captured original enemy vehicle body/leg records (not player items).
Use a reserved offline ID range; preserve each original stat and art field.
The server's precise per-encounter composition was not captured.
"""
import base64,json,zlib
from pathlib import Path
from offline_catalog import catalog,decode,encode,SOURCE,native_ids
from offline_bosses import data as boss_data

FIRST=62000
CHAINS={
 'jeep:1':(24271,23671),'jeep:2':(24421,23821),'jeep:3':(23371,23071),
 'tank:1':(24571,23971),'tank:2':(24721,24121),'tank:3':(23521,23221),
}
TIER_OFFSETS={0:0,1:10,2:30,3:60,4:100,10:150}

def power_rating(row):return TIER_OFFSETS[row['specialStatus']]+row['displayLevel']

def records():
    all_rows=decode(zlib.decompress(SOURCE.read_bytes()))
    selected={}; chains={}; mapping={}
    for key,pair in CHAINS.items():
        chains[key]=[]
        for kind,chain in zip(('torso','leg'),pair):
            rows=sorted((r for r in all_rows if r['chainID']==chain),key=power_rating)
            if [power_rating(r) for r in rows]!=list(range(1,152)):raise ValueError(('vehicle chain coverage',chain))
            if any(r['type']!=kind or not r['isDeprecated'] or r['isInShop'] or r['damageType']!=int(key[-1]) for r in rows):raise ValueError(('vehicle chain metadata',chain))
            for row in rows:
                group=row['_grp']; art=Path('extracted/itemsLibrary1/scripts/com/supermechs/itemsLibrary1')/(group+'.as')
                if not art.is_file():raise ValueError(('missing vehicle art',group))
                old=row['itemID']; mapping[old]=FIRST+len(mapping); selected[old]=row
            chains[key].append([mapping[r['itemID']] for r in rows])
    reserved=set(native_ids())|{r['itemID'] for r in catalog()[0]}|{r['itemID'] for r in boss_data()[1]}|set(range(60000,60091))
    if len(mapping)!=1812 or set(mapping.values())&reserved or max(mapping.values())>65535:raise ValueError('vehicle ID collision')
    out=[]
    for old,row in selected.items():
        r=row.copy(); r['itemID']=mapping[old]; r['chainID']=mapping[r['chainID']]
        if r['upgradeToItemID']>0:r['upgradeToItemID']=mapping[r['upgradeToItemID']]
        out.append(r)
    return out,chains,mapping

def generate():
    rows,chains,_=records(); payload=base64.b64encode(zlib.compress(encode(rows),9)).decode()
    return '''package {
import flash.utils.getDefinitionByName;
public class OfflineVehicles {
    private static const RECORDS:String='''+json.dumps(payload)+''';
    private static const CHAINS:Object='''+json.dumps(chains,separators=(',',':'))+''';
    public static function install(db:Object,forbidden:Object):void {
        var L:Class=getDefinitionByName("net.battleMechsMulti.data.ItemDBLoader") as Class;
        var loader:Object=new L(RECORDS);
        while(!loader.process(1000)){}
        var count:int=0;
        for each(var r:Object in loader.getResult()){
            if(db[r.itemID]!=null||!r.isDeprecated||r.isInShop)throw Error("Vehicle ID collision "+r.itemID);
            db[r.itemID]=r;forbidden[r.itemID]=true;count++;
        }
        if(count!=1812)throw Error("Vehicle record count "+count);
    }
    public static function body(dm:Object,kind:String,element:int,pr:int):Array {
        var chain:Array=CHAINS[kind+":"+element];
        if(!chain||pr<1)return null;
        var i:int=Math.min(151,pr)-1, torso:int=chain[0][i],leg:int=chain[1][i];
        if(!dm.itemsDB[torso]||!dm.itemsDB[leg])return null;
        return [[torso,"torso",0],[leg,"leg",0]];
    }
}
}
'''
