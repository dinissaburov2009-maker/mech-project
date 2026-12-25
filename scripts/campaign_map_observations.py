"""Validate visually reconstructed maps, keyed to native mission order."""
import csv,re
from pathlib import Path

def layouts():
    rows=list(csv.DictReader(Path('data/campaign_map_observations.csv').open()))
    source=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as').read_text()
    codes=set(re.findall(r'missionMapObjectDB\["([A-Z0-9]+)"\]',source))
    result={}
    for r in rows:
        story,chapter,number,t,rs,cs,start=(int(r[x]) for x in ('story','chapter','mission','source_seconds','rows','columns','start'))
        path=r['path']; key=f'{story}:{chapter}:{path}:{number}'
        assert story in (0,1,3) and 1<=chapter<=7 and path in ('main','side') and number>0 and t>0 and key not in result
        assert r['source']=={0:'sx6dsr4YaEE',1:'NNuzNh0RHBg',3:'VeJ2p5u7zOc'}[story] and t%(5 if story==0 else 10)==0
        assert 1<=rs<=20 and 1<=cs<=20 and 1<=start<=rs*cs and r['confidence'].startswith('visual_')
        coords=[];enemies=0
        for group in r['layout'].split('|'):
            code,*tiles=group.split('_'); assert code in codes and tiles
            coords.extend(map(int,tiles)); enemies+=len(tiles) if re.fullmatch(r'[MTJ][123]',code) else 0
        assert enemies and len(coords)==len(set(coords)) and start not in coords and all(1<=n<=rs*cs for n in coords)
        result[key]={'rows':rs,'columns':cs,'startLocation':start,'layout':r['layout']}
    return result
