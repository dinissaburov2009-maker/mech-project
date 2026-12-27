"""Independent exact captured Tier1 #468 data adapter; staged, not shipped."""
import hashlib,json,zlib
from pathlib import Path
from offline_catalog import catalog,decode,SOURCE
from offline_bosses import data as boss_data
from offline_vehicles import records
from offline_raid import map_enemies

def gitblob(p):
    b=Path(p).read_bytes()
    return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()

def data():
    original='data/raid468_sanitized_reference.json'
    review='data/raid468_native_mapping_review.json'
    assert gitblob(original)=='ec94cd7b5d5c70aa4ed5cd5cfcd1b6377ffcf05f'
    assert gitblob(review)=='e27defdb70774d2108048242745b514a1eba3a97'
    capture=json.loads(Path(original).read_text()); r=capture['snapshot']
    assert capture['observedDays']==[1,2]
    assert (r['raidID'],r['currentLevel'],r['raidDay'],r['mechsPerPlayer'])==(468,0,2,1)
    assert r['mapLayout']=={'themeID':1,'layout':{'rows':5,'columns':5,'startLocation':23,'layout':'X1_8_9_11_12|B3_1|J1_18|M1_15|XX_21_22_24_25'}}
    assert r['reward']=={'boxes':[],'gold':3000,'items':[],'tokens':2,'xp':0}
    active,mapping,_=catalog();_,boss=boss_data();vehicle,_,vm=records()
    raw={x['itemID']:x for x in decode(zlib.decompress(SOURCE.read_bytes()))}
    rosters=map_enemies(r,active,mapping,boss,vehicle,vm,raw)
    assert [(g['type'],g['mapCount'],len(g['members'])) for g in rosters]==[('JP',1,1),('TK',0,1),('ME',1,1),('BS',1,1)]
    check=json.loads(Path(review).read_text())['roleStructures']
    for g in rosters:
        for a,b in zip(g['members'],check[g['type']]):
            assert len(a)==len(b)
            for x,y in zip(a,b):
                assert (x['slot'],x['original'],x['item'],x['color'])==(y['slotName'],y['originalItemID'],y['localItemID'],y['colorID'] or 0)
    # Dot67's mapping review marked the perk candidate as not installed;
    # v110's complete existing boss-only generator proves it IS installed.
    assert 1159 in {x['itemID'] for x in boss}
    out={k:r[k] for k in ('raidID','raidDay','currentLevel','attemptedLevel','mechsPerPlayer','mapLayout','reward')}
    out['rosters']=rosters
    return out

def generate():
    row=json.dumps(data(),separators=(',',':'))
    return 'package { public class OfflineRaid468 { public static function snapshot():Object { return JSON.parse('+json.dumps(row)+'); } } }'

if __name__=='__main__':print(json.dumps(data(),separators=(',',':')))
