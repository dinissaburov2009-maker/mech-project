"""One exact captured raid snapshot and all native-preview rosters.

Only a separately validated 1v1 ghost remains playable until full raid-map
routing is proven. Original vehicle/perk records stay enemy-only.
"""
import json,re,zipfile,zlib
from offline_catalog import catalog,decode,SOURCE,native_ids
from offline_bosses import data as boss_data
from offline_vehicles import records as vehicles

GROUPS={'JP':('JP','J1','J2','J3'),'TK':('TK','T1','T2','T3'),
        'ME':('ME','M1','M2','M3'),'BS':('BS','B1','B2','B3')}
ALLOWED_SLOTS={'leg','torso','sideWeapon1','sideWeapon2','sideWeapon3','sideWeapon4','topWeapon1','topWeapon2',
               'drone','shield','teleport','charge','harpoon','perk',*(f'module{i}' for i in range(1,9))}

def layout_counts(row):
    layout=row['mapLayout']['layout']
    cells=layout['rows']*layout['columns']; start=layout['startLocation']
    assert 1<=start<=cells
    groups={}
    seen=set()
    for chunk in layout['layout'].split('|'):
        label,*positions=chunk.split('_')
        assert re.fullmatch(r'[A-Z][A-Z0-9]',label) and positions and label not in groups
        positions=[int(x) for x in positions]
        assert all(1<=x<=cells for x in positions) and len(positions)==len(set(positions)) and not seen.intersection(positions)
        seen.update(positions);groups[label]=positions
    assert start not in seen
    return {type_:sum(len(groups.get(k,[])) for k in labels) for type_,labels in GROUPS.items()}

def map_enemies(row, active, mapping, boss_support, vehicle_rows, vehicle_map, raw):
    native=native_ids()
    boss_ids={r['itemID'] for r in boss_support}
    offline={r['itemID']:r for r in active+boss_support+vehicle_rows}
    assert len(offline)==len(active)+len(boss_support)+len(vehicle_rows)
    count=layout_counts(row)
    result=[]
    assert set(row['enemies'])==set(GROUPS)
    for typ,labels in GROUPS.items():
        teams=row['enemies'][typ]
        assert len(teams)==row['mechsPerPlayer']
        members=[]
        for parts in teams:
            slots=set(); mapped=[]
            for p in parts:
                assert set(p)=={'itemID','slotName','colorID'}
                i=p['itemID'];s=p['slotName'];c=p['colorID'] or 0
                assert s in ALLOWED_SLOTS and s not in slots and i in raw and 0<=c<=255
                slots.add(s)
                m=mapping.get(i,vehicle_map.get(i,i if i in boss_ids else None))
                assert m in offline and m not in native
                assert offline[m]['_grp']==raw[i]['_grp'] and offline[m]['type']==raw[i]['type']
                if i not in mapping:
                    assert offline[m]['isDeprecated'] and not offline[m]['isInShop']
                if s in ('leg','torso','drone','charge','teleport','harpoon','shield','perk'):
                    assert raw[i]['type']==s
                elif s.startswith('module'): assert raw[i]['type']=='module'
                elif s.startswith('sideWeapon'): assert raw[i]['type']=='sideWeapon'
                elif s.startswith('topWeapon'): assert raw[i]['type']=='topWeapon'
                mapped.append({'slot':s,'item':m,'original':i,'color':c})
            assert {'torso','leg'}<=slots
            members.append(mapped)
        result.append({'type':typ,'mapCount':count[typ],'members':members})
    return result

def data():
    with zipfile.ZipFile('reports/capture.zip') as archive:
        raid=json.loads(archive.read('original_capture_clean.json'))['initial']['raidData']
    assert (raid['raidID'],raid['raidDay'],raid['currentLevel'],raid['mechsPerPlayer'])==(467,5,3,2)
    assert raid['mapLayout']['layout']=={'startLocation':39,'rows':6,'layout':'X1_10_11_12_18_23_25_27_30_34|B3_4|M3_2_6|XX_36_37_38_40_41_42|T3_24_26','columns':7}
    assert raid['mapLayout']['themeID']==4 and raid['reward']['gold']==9000 and raid['reward']['tokens']==4
    rows,mapping,_=catalog();db={r['itemID']:r for r in rows}
    _,boss_support=boss_data()
    vehicle_rows,_,vehicle_map=vehicles()
    raw={x['itemID']:x for x in decode(zlib.decompress(SOURCE.read_bytes()))}
    roster=map_enemies(raid,rows,mapping,boss_support,vehicle_rows,vehicle_map,raw)
    assert [(v['type'],v['mapCount'],len(v['members'])) for v in roster]==[('JP',0,2),('TK',2,2),('ME',2,2),('BS',1,2)]
    parts=[]
    for p in raid['enemies']['ME'][0]:
        item=mapping[p['itemID']]
        row=db[item]
        assert not row['isDeprecated']
        parts.append({'slot':p['slotName'],'item':item,'color':p['colorID'] or 0})
    assert len(parts)==13 and sum(db[p['item']]['weight'] for p in parts)==773
    preview={k:raid[k] for k in ('raidID','raidDay','currentLevel','attemptedLevel','mechsPerPlayer','mapLayout','reward')}
    preview['enemyParts']={k:[len(e) for e in v] for k,v in raid['enemies'].items()}
    preview['rosters']=roster
    preview['practice']={'format':'MECH-GHOST-1','nick':'Captured Raid Mech','parts':parts}
    return preview

def generate():
    payload=data()
    print('Original raid snapshot 467: tier4, map6x7, 5 encounter groups / 6 visible preview mechs, plus isolated single practice opponent')
    return 'package { public class OfflineRaid { public static function snapshot():Object { return JSON.parse('+json.dumps(json.dumps(payload,separators=(',',':')))+'); } } }'
