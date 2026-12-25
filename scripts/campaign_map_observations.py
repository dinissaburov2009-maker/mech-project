"""Validate visually reconstructed maps, keyed to native mission order."""
import csv,re
from collections import deque
from pathlib import Path

def layouts():
    rows=list(csv.DictReader(Path('data/campaign_map_observations.csv').open()))
    source=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as').read_text()
    codes=set(re.findall(r'missionMapObjectDB\["([A-Z0-9]+)"\]',source))
    result={}
    for r in rows:
        story,chapter,number,t,rs,cs,start=(int(r[x]) for x in ('story','chapter','mission','source_seconds','rows','columns','start'))
        path=r['path']; key=f'{story}:{chapter}:{path}:{number}'
        assert story in (0,1,3) and 1<=chapter<=7 and path in ('main','side') and number>0 and key not in result
        mode=r.get('mode','')
        if r['source'].startswith('https://'):
            assert r['source']=='https://community.supermechs.com/topic/2972-can-someone-point-out-hottest-city-for-most-ennemis/' and t==0 and key=='0:7:side:2' and mode=='2'
        else:
            assert r['source']=={0:'sx6dsr4YaEE',1:'NNuzNh0RHBg',3:'VeJ2p5u7zOc'}[story] and t>0 and t%(5 if story==0 else 10)==0 and mode==''
        assert 1<=rs<=20 and 1<=cs<=20 and 1<=start<=rs*cs and r['confidence'].startswith('visual_')
        coords=[];enemies=set();blocked=set()
        for group in r['layout'].split('|'):
            code,*tiles=group.split('_'); assert code in codes and tiles
            positions=set(map(int,tiles));coords.extend(map(int,tiles))
            if re.fullmatch(r'(?:[MTJ][123]|B[123]|BS)',code):enemies.update(positions)
            if re.fullmatch(r'(?:B[123]|BS)',code):assert len(positions)==1 and r['confidence'] in ('visual_boss_grid_shared','visual_boss_grid')
            if re.fullmatch(r'X(?:X|\d+)',code):blocked.update(positions)
        assert enemies and len(coords)==len(set(coords)) and start not in coords and all(1<=n<=rs*cs for n in coords)
        # Conservative four-neighbor reachability: destroyable structures
        # are traversable once cleared, native regular/invisible blocks are not.
        seen={start};todo=deque([start])
        while todo:
            pos=todo.popleft();x=(pos-1)%cs;y=(pos-1)//cs
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                xx,yy=x+dx,y+dy
                if 0<=xx<cs and 0<=yy<rs:
                    q=yy*cs+xx+1
                    if q not in seen and q not in blocked:seen.add(q);todo.append(q)
        assert enemies<=seen, (key, 'unreachable mandatory enemies', enemies-seen)
        result[key]={'rows':rs,'columns':cs,'startLocation':start,'layout':r['layout']}
        if mode!='':result[key]['mode']=int(mode)
    return result
