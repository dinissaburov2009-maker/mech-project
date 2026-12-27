"""Regression for paired visual grid additions; not runtime playback proof."""
import csv,sys,re
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
from campaign_map_observations import layouts,paired_rows
from campaign_coverage import THEMES

registry=layouts()
original={(r['story'],r['chapter'],r['path'],r['mission']) for r in
          csv.DictReader(Path('data/campaign_map_observations.csv').open())}
rows=list(paired_rows())
assert len(rows)==68
selected={(r['chapter'],r['path'],r['mission']) for r in rows}
# 34 of the 36 historically double-missing locations. Deliberately leave
# the two chapter 2 side boards with uncertain start positions as evidence-only.
index={(r['chapter'],r['path'],r['mission']):r for r in
       csv.DictReader(Path('data/original_team_video_map_pairs.csv').open())}
missing={k for k,r in index.items() if r['prior_2v2_candidate']==r['prior_3v3_candidate']=='0'}
assert len(missing)==36
assert selected==missing-{('2','side','2'),('2','side','3')}

# Every selected board has one typed enemy element corroborated by the
# unique highest resistance on at least one visible 3v3 HUD panel. The
# map sprite remains the primary criterion; this check is corroboration.
hud={}
for r in csv.DictReader(Path('data/original_3v3_video_hud.csv').open()):
    k=(r['chapter'],r['path'],r['mission'])
    resistance=[int(r[c]) for c in ('physical_resistance','heat_resistance','energy_resistance')]
    peak=max(resistance)
    if resistance.count(peak)==1:
        hud.setdefault(k,set()).add(str(resistance.index(peak)+1))
for k in selected:
    lay=registry['3:'+':'.join(k)]['layout']
    types={g[1] for g in lay.split('|') if re.match(r'[MTJ][123]_',g)}
    assert len(types)==1 and types<=hud[k], (k,types,hud.get(k))

for ch,path,m in selected:
    a,b=(registry[f'{story}:{ch}:{path}:{m}'] for story in (1,3))
    assert a==b and 'mode' not in a
    assert all(not re.fullmatch(r'B[123S]',g.split('_')[0]) for g in a['layout'].split('|'))
    assert all((story,ch,path,m) not in original for story in ('1','3'))
assert len(registry)==len(original)+len(rows)
native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
counts=Counter();slots={}
for args in re.findall(r'this.createWorldMapMissionLocationData\((.*?)\);',native):
    p=args.split(',')
    ch=1 if len(p)<6 else THEMES[p[5]]
    path='side' if len(p)>3 and p[3]=='false' else 'main'
    counts[(ch,path)]+=1
    slots[(str(ch),path,str(counts[(ch,path)]))]='SUB_TYPE_MISSION_BOSS' in args
assert len(slots)==76
assert all(slots[k] is False for k in selected)
print(f'{len(selected)} paired visual layouts; validated native object codes, start cells, occupancy, and enemy/loot reachability.')
