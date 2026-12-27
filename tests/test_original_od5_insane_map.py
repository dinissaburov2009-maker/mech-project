"""One exact visual/native match; does not certify other solo difficulties."""
import re
import sys
from pathlib import Path
from collections import deque
sys.path.insert(0,str(Path('scripts').resolve()))
from campaign_map_observations import layouts

key='0:7:main:5'
all_maps=layouts()
observed=all_maps[key]
assert observed['mode']==2
assert (observed['rows'],observed['columns'],observed['startLocation'])==(5,6,27)
manager=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
native=[]
for body in re.findall(r'_missionLayouts_regular\[1\]\.push\(\{(.*?)\}\);',manager,re.S):
    r,c,s,l=re.search(r'"rows":(\d+),\s*"columns":(\d+),\s*"startLocation":(\d+),\s*"layout":"([^"]+)"',body).groups()
    native.append((int(r),int(c),int(s),l))
generic=observed['layout'].replace('J2_','JP_').replace('T2_','TK_').replace('M2_','ME_')
assert (5,6,27,generic) in native
groups={g.split('_')[0]:set(map(int,g.split('_')[1:])) for g in observed['layout'].split('|')}
assert groups['J2']=={4} and groups['M2']=={8} and groups['T2']=={22}
assert not any(k in groups for k in ('B1','B2','B3','BS'))
seen={27}; pending=deque(seen)
while pending:
    pos=pending.popleft()
    x,y=(pos-1)%6,(pos-1)//6
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        xx,yy=x+dx,y+dy
        q=yy*6+xx+1
        if 0<=xx<6 and 0<=yy<5 and q not in seen and q not in groups['XX']:
            seen.add(q);pending.append(q)
assert groups['J2']|groups['M2']|groups['T2']|groups['L1']<=seen
team=Path('scripts/LocalCampaignTeam.as').read_text()
assert 'int(layout.mode)!=mode' in team
assert 'if(story==1||story==3){' in team and 'layout=observedLayout(story==1?3:1,loc,mode);' in team
assert 'chooseLayout(0,loc,dm.singlePlayerM.missionLayouts_regular[loc.difficulty],p.currentMissionMode);' in team
assert 'if(tile>0)element=tile;' in Path('scripts/OfflineOpponents.as').read_text()
print('OD5 Insane: native geometry, typed heat units, loot and enemy reachability, solo-mode scope passed.')
