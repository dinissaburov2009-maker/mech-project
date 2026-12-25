"""One exact captured raid snapshot. No server events, rewards or invented maps."""
import json,zipfile
from offline_catalog import catalog

def data():
    with zipfile.ZipFile('reports/capture.zip') as archive:
        raid=json.loads(archive.read('original_capture_clean.json'))['initial']['raidData']
    assert (raid['raidID'],raid['raidDay'],raid['currentLevel'],raid['mechsPerPlayer'])==(467,5,3,2)
    assert raid['mapLayout']['layout']=={'startLocation':39,'rows':6,'layout':'X1_10_11_12_18_23_25_27_30_34|B3_4|M3_2_6|XX_36_37_38_40_41_42|T3_24_26','columns':7}
    assert raid['mapLayout']['themeID']==4 and raid['reward']['gold']==9000 and raid['reward']['tokens']==4
    rows,mapping,_=catalog();db={r['itemID']:r for r in rows}
    parts=[]
    for p in raid['enemies']['ME'][0]:
        item=mapping[p['itemID']]
        row=db[item]
        assert not row['isDeprecated']
        parts.append({'slot':p['slotName'],'item':item,'color':p['colorID'] or 0})
    assert len(parts)==13 and sum(db[p['item']]['weight'] for p in parts)==773
    preview={k:raid[k] for k in ('raidID','raidDay','currentLevel','attemptedLevel','mechsPerPlayer','mapLayout','reward')}
    preview['enemyParts']={k:[len(e) for e in v] for k,v in raid['enemies'].items()}
    preview['practice']={'format':'MECH-GHOST-1','nick':'Captured Raid Mech','parts':parts}
    return preview

def generate():
    payload=data()
    print('Original raid snapshot 467: day5 tier3, map6x7, one exact active 773kg practice mech')
    return 'package { public class OfflineRaid { public static function snapshot():Object { return JSON.parse('+json.dumps(json.dumps(payload,separators=(',',':')))+'); } } }'
