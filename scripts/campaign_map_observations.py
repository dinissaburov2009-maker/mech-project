"""Validate visually reconstructed maps, keyed to native mission order."""
import csv,re
from collections import deque
from pathlib import Path

# Paired guide boards (2024) plus explicit same-map-across-difficulty
# statement corroborate the Insane reference at these five boss locations.
# Keep source row's mode intact; this is only an inferred fallback.
TEAM_BOSS_CROSSMODE={(1,'main',6),(2,'main',7),(5,'main',8),(6,'main',11),(7,'main',8)}

def paired_rows():
    """Only add regular boards indexed in both visual sources, never replace an existing map."""
    pairs={(r['chapter'],r['path'],r['mission']):r for r in
           csv.DictReader(Path('data/original_team_video_map_pairs.csv').open())}
    seen=set()
    for r in csv.DictReader(Path('data/campaign_team_map_visual_candidates.csv').open()):
        key=(r['chapter'],r['path'],r['mission'])
        assert key not in seen;seen.add(key)
        p=pairs[key]
        assert p['prior_2v2_candidate']==p['prior_3v3_candidate']=='0'
        assert p['visual_geometry']=='same_visible_object_and_group_positions'
        assert r['confidence']=='visual_paired_grid'
        for story,suffix in ((1,'2v2'),(3,'3v3')):
            source,seconds=r['source_'+suffix],r['seconds_'+suffix]
            assert source==p['source_'+suffix] and seconds==p['seconds_'+suffix]
            assert source=={1:'NNuzNh0RHBg',3:'VeJ2p5u7zOc'}[story] and int(seconds)>0
            yield {**r,'story':str(story),'source':source,'source_seconds':seconds,'mode':''}

def layouts():
    rows=list(csv.DictReader(Path('data/campaign_map_observations.csv').open()))
    rows.extend(paired_rows())
    source=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as').read_text()
    codes=set(re.findall(r'missionMapObjectDB\["([A-Z0-9]+)"\]',source))
    result={}
    for r in rows:
        story,chapter,number,t,rs,cs,start=(int(r[x]) for x in ('story','chapter','mission','source_seconds','rows','columns','start'))
        path=r['path']; key=f'{story}:{chapter}:{path}:{number}'
        assert story in (0,1,3) and 1<=chapter<=7 and path in ('main','side') and number>0 and key not in result
        mode=r.get('mode','')
        if r['source'].startswith('https://'):
            archive={
                '3:5:main:8':'https://media.invisioncic.com/b306313/monthly_2025_01/LV81.thumb.jpg.6168c4c8e21ad6d201e0e4366f29335f.jpg',
                '3:6:main:9':'https://media.invisioncic.com/b306313/monthly_2025_01/bandicam2025-01-1313-32-28-432.thumb.jpg.e717ecf58baacc9c8b97ddb11a6540ea.jpg',
                '3:6:main:11':'https://media.invisioncic.com/b306313/monthly_2025_01/bandicam2025-01-1313-56-47-875.thumb.jpg.1169829a2cd18acbd45d0ec3eab8e8ec.jpg',
                '3:7:main:4':'https://media.invisioncic.com/b306313/monthly_2025_01/OD4A.thumb.jpg.3a92ea9ed0835c16bbd40126df2b8da5.jpg',
                '3:7:main:5':'https://media.invisioncic.com/b306313/monthly_2025_01/OD5A.thumb.jpg.05917c706510764219ae1faacba1c1e6.jpg',
                '3:7:main:6':'https://media.invisioncic.com/b306313/monthly_2025_01/OD6A.thumb.jpg.0e2b0f7fb47f13ff69c20841872c5c1a.jpg',
            }
            assert t==0 and ((key=='0:7:side:2' and mode=='2' and r['source']=='https://community.supermechs.com/topic/2972-can-someone-point-out-hottest-city-for-most-ennemis/') or (mode=='1' and archive.get(key)==r['source']))
        elif r['source']=='DRZf3_oQ38g':
            # Historical Hard occupies the same exact native template cells.
            # Cross-mode use is a candidate; preserve typed enemy count, loot
            # and native positions instead of arbitrary fallback rotation.
            assert story==0 and chapter==5 and path=='main' and 1<=number<=7 and mode==''
            spec=[(1,4,37,2),(1,5,121,3),(1,6,204,1),(1,7,290,2),(1,8,381,3),(1,9,1418,2),(2,3,1506,3)]
            diff,index,seconds,element=spec[number-1]
            assert t==seconds and r['confidence']=='visual_native_template_hard_crossmode_candidate'
            native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
            templates=[b for d,b in re.findall(r'_missionLayouts_regular\[(\d+)\]\.push\(\{(.*?)\}\);',native,re.S) if int(d)==diff]
            a,b,c,raw=re.search(r'"rows":(\d+),\s*"columns":(\d+),\s*"startLocation":(\d+),\s*"layout":"([^"]+)"',templates[index]).groups()
            assert (rs,cs,start)==tuple(map(int,(a,b,c)))
            typed={'ME':f'M{element}','TK':f'T{element}','JP':f'J{element}'}
            assert r['layout']=='|'.join(typed.get(g.split('_',1)[0],g.split('_',1)[0])+'_'+g.split('_',1)[1] for g in raw.split('|'))
        elif r['source']=='T2-E7N-Vzws':
            # Original 2022 OD5 Insane map, native geometry plus observed heat enemies.
            assert key=='0:7:main:5' and t==937 and mode=='2'
            assert r['confidence']=='visual_grid_native_confirmed'
        elif r['confidence']=='visual_boss_grid_generic_roles':
            # 2024 complete solo Insane board silhouettes, untyped enemy
            # roles. Source geometry retained independently; exact native
            # structure art/element choice is a candidate, not claimed.
            assert story==0 and path=='main' and 2<=chapter<=6 and mode=='2'
            by={(int(v['chapter']),int(v['mission'])):v for v in csv.DictReader(Path('data/original_1v1_insane_boss_geometry.csv').open())}
            v=by[chapter,number];assert r['source']==v['source']=='Cywnzaxvo9Q' and t==int(v['source_seconds'])
            assert (rs,cs,start)==tuple(int(v[x]) for x in ('rows','columns','start'))
            struct={'BUNKER':'SI1','ROUND':'SD1','CYLINDER':'SG1','SQUARE':'SH1','TRIANGLE':'SC1','RAMP':'SA1','TOWER3':'SF1','WINGS':'SB1'}
            assert r['layout']=='|'.join(struct.get(g.split('_',1)[0],g.split('_',1)[0])+'_'+g.split('_',1)[1] for g in v['geometry'].split('|'))
        elif r['source']=='Cywnzaxvo9Q':
            # 2024 Insane storyboard stills matched against native vector
            # symbols, not recovered server strings. Explicitly mode-scoped.
            assert (key,t) in {('1:2:main:7',1150),('3:2:main:7',3270),('1:5:main:8',1760),('1:6:main:11',2130),('1:1:main:6',1020),('3:1:main:6',2980),('1:7:main:8',2540),('3:7:main:8',5960),('0:7:main:8',830)} and mode=='2'
            assert r['confidence']==('visual_boss_grid' if key=='0:7:main:8' else 'visual_boss_grid_shared')
        elif r['confidence']=='visual_paired_grid':
            assert story in (1,3) and mode==''
        else:
            assert r['source']=={0:'sx6dsr4YaEE',1:'NNuzNh0RHBg',3:'VeJ2p5u7zOc'}[story] and t>0 and t%(5 if story==0 else 10)==0 and mode==''
        assert 1<=rs<=20 and 1<=cs<=20 and 1<=start<=rs*cs and r['confidence'].startswith('visual_')
        coords=[];enemies=set();blocked=set();loot=set()
        for group in r['layout'].split('|'):
            code,*tiles=group.split('_'); assert code in codes and tiles
            positions=set(map(int,tiles));coords.extend(map(int,tiles))
            if re.fullmatch(r'(?:[MTJ][123]|ME|TK|JP|B[123]|BS)',code):enemies.update(positions)
            if re.fullmatch(r'(?:B[123]|BS)',code):assert len(positions)==1 and r['confidence'] in ('visual_boss_grid_shared','visual_boss_grid','visual_boss_grid_generic_roles')
            if re.fullmatch(r'X(?:X|\d+)',code):blocked.update(positions)
            if re.fullmatch(r'L[123]',code):loot.update(positions)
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
        if r['confidence']=='visual_paired_grid':
            assert loot<=seen, (key, 'unreachable visible loot', loot-seen)
        result[key]={'rows':rs,'columns':cs,'startLocation':start,'layout':r['layout']}
        if mode!='':result[key]['mode']=int(mode)
    return result
