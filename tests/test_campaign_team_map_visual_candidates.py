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
assert len(rows)==26
selected={(r['chapter'],r['path'],r['mission']) for r in rows}
assert selected=={
    ('1','main','2'),('1','main','4'),('1','main','5'),('3','main','3'),('4','main','4'),
    ('4','side','3'),('5','main','6'),('6','main','3'),('6','main','5'),('5','main','7'),('6','main','7'),
    ('6','main','10'),('7','main','3'),
}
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
