"""Report original campaign location coverage without equating a visual reconstruction with exact server data."""
import collections,csv,re,sys
from pathlib import Path
from campaign_map_observations import layouts,paired_rows,TEAM_BOSS_CROSSMODE
THEMES={'MAP_THEME_DESERT':1,'MAP_THEME_FOREST':2,'MAP_THEME_SEA':3,'MAP_THEME_SNOW':4,'MAP_THEME_LAVA':5,'MAP_THEME_WASTELAND':6,'MAP_THEME_TOWER':7}

def coverage():
    native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
    count=collections.Counter();locs=[]
    for args in re.findall(r'this.createWorldMapMissionLocationData\((.*?)\);',native):
        p=args.split(','); chapter=1 if len(p)<5 else THEMES[p[5]]; path='side' if len(p)>3 and p[3]=='false' else 'main';count[(chapter,path)]+=1
        locs.append((chapter,path,count[(chapter,path)],'SUB_TYPE_MISSION_BOSS' in args))
    assert len(locs)==76
    observed=layouts(); rows=[]
    map_rows={f"{r['story']}:{r['chapter']}:{r['path']}:{r['mission']}":r for r in csv.DictReader(Path('data/campaign_map_observations.csv').open())}
    map_rows.update({f"{r['story']}:{r['chapter']}:{r['path']}:{r['mission']}":r for r in paired_rows()})
    rosters=collections.defaultdict(list)
    for r in csv.DictReader(Path('data/campaign_roster_observations.csv').open()):
        key=f"{r['story']}:{r['chapter']}:{r['path']}:{r['mission']}"
        rosters[key].append(f"reported_count={r['enemy_groups']}:difficulty={r['mode']}:{r['confidence']}")
    loot=collections.defaultdict(list)
    for r in csv.DictReader(Path('data/campaign_loot_observations.csv').open()):
        key=f"{r['story']}:{r['chapter']}:{r['path']}:{r['mission']}"
        grade='player_sample' if r['runs'] else 'player_estimate_or_secondary'
        loot[key].append(f"{grade}:{r['box_type']}:difficulty={r['mode']}")
    for story in (0,1,3):
        for chapter,path,mission,boss in locs:
            key=f'{story}:{chapter}:{path}:{mission}'
            confidence='exact_server_capture' if key=='0:1:main:1' else 'visual_reconstruction' if key in observed else 'missing_original_map'
            source=map_rows.get(key,{})
            mode=source.get('mode') or ('0' if story==0 and chapter==1 and path=='main' and mission<=3 else 'unknown')
            if source.get('confidence')=='visual_native_template_hard_crossmode_candidate':mode='1;0/2_inferred'
            src=source.get('source','')
            if src and not src.startswith('https://'):src=f"https://www.youtube.com/watch?v={src}&t={source['source_seconds']}s"
            fallback=''
            if story in (1,3):
                other=f'{3 if story==1 else 1}:{chapter}:{path}:{mission}'
                candidate=observed.get(other)
                own=observed.get(key)
                if candidate:
                    inferred=[m for m in range(3) if (not own or ('mode' in own and own['mode']!=m)) and ('mode' not in candidate or candidate['mode']==m)]
                    if inferred:
                        fallback=f'inferred_from={other};modes='+'/'.join(map(str,inferred))
                if boss and (chapter,path,mission) in TEAM_BOSS_CROSSMODE:
                    donor=key if own and own.get('mode')==2 else other
                    donor_row=observed[donor];assert donor_row['mode']==2
                    missing=[m for m in range(3) if not any(x and ('mode' not in x or x['mode']==m) for x in (own,candidate))]
                    if missing:fallback+=(';' if fallback else '')+f'crossmode_from={donor};modes='+'/'.join(map(str,missing))
            rows.append({'story':story,'chapter':chapter,'path':path,'mission':mission,'boss':int(boss),'map_evidence':confidence,'map_evidence_mode':mode,'map_source':src,'inferred_team_map_fallback':fallback,'enemy_roster_evidence':'captured_boss_profile; companions unverified' if boss else ';'.join(rosters[key]) or 'unverified_exact_roster','loot_probability_evidence':';'.join(loot[key]) or 'unknown'})
    assert len(rows)==228
    return rows

if __name__=='__main__':
    rows=coverage(); groups=collections.Counter(r['map_evidence'] for r in rows)
    print(dict(groups),file=sys.stderr)
    writer=csv.DictWriter(sys.stdout,fieldnames=rows[0].keys(),lineterminator="\n");writer.writeheader();writer.writerows(rows)
