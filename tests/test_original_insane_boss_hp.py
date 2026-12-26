"""Scoped HP calibration, not server-wide exactness or a full stat-equivalence claim."""
import json,re,sys,zipfile
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
import offline_bosses as boss
from offline_catalog import catalog
from offline_vehicles import power_rating

# Independent original static HUD max HP observations, source:
# https://youtu.be/Cywnzaxvo9Q (Insane mode; seconds below).
expected=[
 (1,18,'MEGA BREAKER',31,1580,1624,1240),
 (1,41,'ULTRA QUAKER',51,2020,2068,1650),
 (3,6,'ROASTER',58,1574,1610,3170),
 (3,18,'DYNAMIC FUSE',68,1884,1914,3490),
 (3,29,'ELECTRO BURN',79,1562,1592,4100),
 (3,41,'MOLTEN BEAST',88,2026,2066,4620),
 (3,70,'COMPLEX BATTALION',117,2454,2490,5850),
 (3,81,'HELL GATE',130,2478,2514,6950),
]
scope={f'{s}:{slot}:{name}':pr for s,slot,name,pr,*_ in expected}
assert boss.INSANE_HP_SCOPE==scope
active,_,_=catalog(); captured,support=boss.data(); by={r['itemID']:r for r in active+support}
chains=defaultdict(dict)
for r in active+support:
    if r['specialStatus'] in (0,1,2,3,4,10):chains[r['chainID']][power_rating(r)]=r
with zipfile.ZipFile('reports/capture.zip') as ar:
    original=json.loads(ar.read('original_capture_clean.json'))['initial']['general']['campaignMissionsData']

def selected(item,pr):
    r=by[item];rating=power_rating(r);chain=chains[r['chainID']]
    if rating==pr or not chain:return r
    if pr in chain:return chain[pr]
    return chain[min(chain) if rating>pr else max(chain)]

def hp(name,pr,mult):
    return round(mult*sum(selected(i,pr)['HPBase'] for field,i in captured[name].items() if field in ('torso','leg') or field.startswith('module')))

for story,slot,name,pr,visual,old,seconds in expected:
    row=original[str(story)][str(slot)][2]
    assert row['enemyPowerRating']==pr and row['difficultyMultiplier']==2.0
    assert hp(name,pr,2.0)==visual and hp(name,pr+2,2.0)==old
    if story==3:
        t=by[captured[name]['teleport']]
        # ROASTER already has a uniform PR58 teleporter; subsequent data
        # records use the original fixed PR61 teleport, retain exact ID.
        assert power_rating(t)==(58 if name=='ROASTER' else 61)
        assert captured[name]['perk']==1159
    assert seconds>0

# No extrapolation to Normal/Hard, unknown keys, changed PR, raids or
# other campaign boss names. Platinum has indistinguishable HP, not scoped.
def calibrated(story,slot,name,mode,pr):
    return mode==2 and scope.get(f'{story}:{slot}:{name}')==pr
for story,slot,name,pr,*_ in expected:
    assert calibrated(story,slot,name,2,pr)
    assert not any(calibrated(story,slot,name,m,pr) for m in (0,1))
    assert not calibrated(story,slot,name,2,pr+1)
    assert not calibrated(story,slot+1,name,2,pr)
assert not calibrated(3,53,'PLATINUM BREAKER',2,100)
assert not calibrated(1,53,'HAVOC',2,65)
assert not calibrated(1,70,'STORM',2,88)
assert not calibrated(1,81,'MADBOY',2,100)
assert not calibrated(0,53,'SABERTOOTH',2,32)
source=boss.generate()
assert json.loads(re.search(r'INSANE_HP_SCOPE:Object=(\{.*?\});',source).group(1))==scope
assert 'mode==2&&INSANE_HP_SCOPE.hasOwnProperty(key)&&int(INSANE_HP_SCOPE[key])==base' in source
assert 'var power:int=base+(calibrated?0:2);' in source
assert 'field=="perk" || (calibrated&&story==3&&field=="teleport") ? id' in source
print('8 verified Insane HP observations, exact guarded base PR, fixed original teleport/perk preserved; all other modes/keys keep +2. No full stat parity claim.')
