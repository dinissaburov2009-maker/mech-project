"""Visually verified mission elements and one reconstructed map, never alter saves."""
import csv,json,re,zipfile,sys
from pathlib import Path
sys.path.insert(0,str(Path("tools").resolve()));import local_campaign as g
rows=list(csv.DictReader(Path("data/campaign_element_observations.csv").open()))
key=lambda r:(int(r["story"]),int(r["chapter"]),r["path"],int(r["mission"]))
assert len(rows)==len(set(map(key,rows)))==38
assert all(r["source"]=="NNuzNh0RHBg" and int(r["damage_type"]) in (1,2,3) and int(r["source_seconds"]) in (10,340,470,610) for r in rows)
team=Path("scripts/LocalCampaignTeam.as").read_text();opp=Path("scripts/OfflineOpponents.as").read_text()
assert 'if(!loc||loc.bossID||loc.subType!=1)return 0;' in team
sys.path.insert(0,str(Path('scripts').resolve()));from campaign_map_observations import layouts,paired_rows
registry=layouts();new_pairs=len(list(paired_rows()))//2
assert len(registry)==72+2*new_pairs and sum(k.startswith("0:") for k in registry)==18 and sum(k.startswith("1:") for k in registry)==29+new_pairs and sum(k.startswith("3:") for k in registry)==25+new_pairs
forum=registry['0:7:side:2'];assert (forum['rows'],forum['columns'],forum['startLocation'],forum['mode'])==(6,6,33,2) and 'M3_3_4_7_13' in forum['layout']
for k in ('1:2:main:7','3:2:main:7'):
    v=registry[k]
    assert (v['rows'],v['columns'],v['startLocation'],v['mode'])==(5,5,23,2)
    assert v['layout']=='L1_1_2_4_5|X1_6_7_9_10|B3_8|SE1_11_15|M3_13|CB1_16_20|T3_17_19|XX_21_22_24_25'
assert 'int(layout.mode)!=mode' in team
# The known matched teams have independently reconstructed equal grids,
# including every native tile code. Never count borrowing as observation.
def grid(v):
    return (v['rows'],v['columns'],v['startLocation'],sorted((int(t),code) for g in v['layout'].split('|') for code,*pos in [g.split('_')] for t in pos))
paired=[k for k in registry if k.startswith('1:') and '3:'+k[2:] in registry]
assert len(paired)==14+new_pairs and all(grid(registry[k])==grid(registry['3:'+k[2:]]) for k in paired)
assert 'if(story==1||story==3)' in team and 'layout=observedLayout(story==1?3:1,loc,mode)' in team
assert team.index('var layout:Object=observedLayout(story,loc,mode)')<team.index('layout=observedLayout(story==1?3:1,loc,mode)')

# Original Insane static donor evidence is separately mode-scoped. Retain Hard
# source row and reciprocal mode-specific sharing; do not extend to Normal.
ev=json.loads(Path('data/original_insane_donor_evidence.json').read_text())
for x in ev['candidates']:
    st=x['boss_pair'][0];k=f"1:{st['chapter']}:main:{st['mission']}"
    a,b=registry[k],registry['3:'+k[2:]]
    assert a['mode']==2 and b['mode']==1 and grid(a)==grid(b)
    assert a['layout']==x['layout'] and x['reachability']['unreachable']==[]
# Additional Insane boss-pair candidates are scoped to mode2 only;
# corroborating physical tank HUD matches captured body/leg stats, but the
# visual grids are not recovered original server strings.
late=json.loads(Path('data/original_campaign_map_crosschecks.json').read_text())
assert len(late['mode2_team_boss_candidates'])==2
for x in late['mode2_team_boss_candidates']:
    assert len(x['locations'])==2 and all(r['story'] in (1,3) for r in x['locations'])
    for r in x['locations']:
        k=f"{r['story']}:{r['chapter']}:{r['path']}:{r['mission']}"; v=registry[k]
        assert (v['rows'],v['columns'],v['startLocation'],v['mode'])==(x['rows'],x['columns'],x['start'],2)
        assert v['layout']==x['proposed_layout'] and x['static_validation']['all_required_reachable']
od8=json.loads(Path('data/original_od8_insane_evidence.json').read_text());v=registry['0:7:main:8']
assert (v['rows'],v['columns'],v['startLocation'],v['mode'])==(7,9,59,2) and v['layout']==od8['proposed_layout']
assert od8['static_validation']['visible_pickup_objects']==21 and od8['static_validation']['all_required_reachable']
# JamAnime January 2025 screenshots explicitly label 3v3 Hard; new
# map rows must be mode-scoped, not silently extended to Normal/Insane.
hard_keys={'3:5:main:8','3:6:main:9','3:6:main:11','3:7:main:4','3:7:main:5','3:7:main:6'}
assert all(registry[k]['mode']==1 for k in hard_keys)
assert {k:v for k,v in registry['3:6:main:9'].items() if k!='mode'}==registry['1:6:main:9']
assert 'B2_11' in registry['3:5:main:8']['layout'] and 'B3_11' in registry['3:6:main:11']['layout']
assert 'SI1_8_9_13_14_15_16_20_21' in registry['3:7:main:5']['layout'] and 'SE1_8_9_13_14_15_16_20_21' in registry['3:7:main:6']['layout']
silent=registry['1:3:main:4'];assert (silent['rows'],silent['columns'],silent['startLocation'])==(3,7,18) and 'M2_8_14' in silent['layout']
known=registry['1:5:main:5'];r,c,start=known['rows'],known['columns'],known['startLocation'];layout=known['layout'];assert (r,c,start)==(7,9,59)
groups={x[0]:list(map(int,x[1:])) for x in (v.split("_") for v in layout.split("|"))}
assert len(groups["SI1"])==24 and set(groups)=={"SI1","T2","M2","L1"}
coords=[p for arr in groups.values() for p in arr]
assert len(coords)==len(set(coords)) and all(1<=i<=r*c for i in coords) and start not in coords
expected={(row-1)*c+col for row in (1,2,5,6) for col in range(3,8)}|{(row-1)*c+col for row in (3,4) for col in (3,7)}
assert set(groups["SI1"])==expected and len(groups["T2"])==2 and len(groups["M2"])==1 and len(groups["L1"])==3
# Derive native display order from the original world-map function. Validate
# all reconstructed mission keys against actual nonboss slots.
manager=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
from collections import Counter
native={};counts=Counter()
for args in re.findall(r'this.createWorldMapMissionLocationData\((.*?)\);',manager):
    p=args.split(','); chapter=1 if len(p)<5 else None
    if chapter is None:
        theme=p[5]; chapter={'MAP_THEME_DESERT':1,'MAP_THEME_FOREST':2,'MAP_THEME_SEA':3,'MAP_THEME_SNOW':4,'MAP_THEME_LAVA':5,'MAP_THEME_WASTELAND':6,'MAP_THEME_TOWER':7}.get(theme)
    if chapter is None:continue
    path='side' if len(p)>3 and p[3]=='false' else 'main';counts[(chapter,path)]+=1
    for story in (0,1,3):native[f'{story}:{chapter}:{path}:{counts[(chapter,path)]}']='SUB_TYPE_MISSION_BOSS' in args
assert all(k in native and native[k]==bool(re.search(r'(^|\|)(BS|B[123])_\d+($|\|)',registry[k]['layout'])) for k in registry)
shared=registry['1:3:main:7'];assert shared==registry['3:3:main:7'] and (shared['rows'],shared['columns'],shared['startLocation'])==(7,7,46) and 'B1_11' in shared['layout'] and 'SB1_17_19' in shared['layout']
frozen=registry['1:4:main:7'];assert (frozen['rows'],frozen['columns'],frozen['startLocation'])==(7,7,46) and 'B2_25' in frozen['layout']
assert 'OBSERVED_LAYOUTS.hasOwnProperty(key)' in team and 'var layoutStory:int=story==3?1:story;' in team
assert 'return layouts[(uint(loc.campaignID)+31*layoutStory+7*uint(loc.chapterID))%layouts.length];' in team
assert 'Math.random()*layouts.length' not in team
# Count evidence may constrain a fallback, never be represented as a map.
assert 'loc.displayNumber==7&&mode==0' in team and 'loc.displayNumber==6&&mode==2' in team
assert 'rosterConstrainedFallback(story,loc,mode)' in team and '0:7:main:7' not in registry and '0:7:main:6' not in registry
assert 'M3_5_12_13' in team and 'J3_9_10' in team and 'T3_3_32' in team and 'M2_3_6_7' in team
from campaign_coverage import coverage
cv={(r['story'],r['chapter'],r['path'],r['mission']):r for r in coverage()}
assert cv[(0,7,'main',7)]['map_evidence']=='missing_original_map' and 'reported_count=7' in cv[(0,7,'main',7)]['enemy_roster_evidence']
assert cv[(0,7,'side',2)]['map_evidence_mode']=='2'
assert cv[(1,7,'main',5)]['map_evidence']=='missing_original_map' and cv[(1,7,'main',5)]['inferred_team_map_fallback']=='inferred_from=3:7:main:5;modes=1'
assert cv[(3,4,'main',7)]['map_evidence']=='missing_original_map' and cv[(3,4,'main',7)]['inferred_team_map_fallback']=='inferred_from=1:4:main:7;modes=0/1/2'
assert not any(r['inferred_team_map_fallback'] for r in cv.values() if r['story']==0)

assert cv[(0,3,'main',4)]['map_evidence']=='missing_original_map' and cv[(0,3,'main',4)]['enemy_roster_evidence'].count('reported_count=6')==2
assert 'loc.chapterID==3&&loc.displayNumber==4&&mode==0' in team and 'TK_2_3_6_7_10_11' in team

assert team.index('var layout:Object=chooseLayout(story,loc,layouts,mode)')<team.index('p.updateMissionData(mission)')<team.index('dm.saveGuestData("local campaign team create")')
assert 'p.currentMissionSlot<=2' in team and 'p.mission_progress.length||p.mission_playerPosition!=p.mission_startingPosition' in team
assert 'LocalCampaignTeam.prepareSoloMap(dm); LocalBossMap.prepare(dm); LocalCampaignResume.record(dm)' in Path('scripts/fix_admin_ui.py').read_text()
assert 'LocalCampaignTeam.tileElement(dm)' in opp and 'getCurrentMissionPosition()' in team
assert 'observedLayout' not in Path("scripts/LocalCampaignResume.as").read_text()
assert 'LocalCampaignTeam.observedElement(dm.myProfile.currentStoryID,mission)' in opp and 'if(!parts&&element>0)parts=make(dm,pr);' in opp
assert 'if(element<1||element>3)return pool;' in opp and 'finally { dm.itemsByTypeAndPowerRating=oldPool; }' in opp
with zipfile.ZipFile("reports/capture.zip") as z:
 capture=json.loads(z.read("original_capture_clean.json"))["initial"]["general"]["campaignMissionsData"]
v=capture["1"]["50"][0];assert v["battleCreditsCost"]==4
v=capture["1"]["81"][1];assert (v["battleCreditsCost"],v["min"]["gold"],v["min"]["xp"],v["clanBossTickets"])==(12,21000,15000,7)
v=capture["0"]["81"][2];assert (v["battleCreditsCost"],v["min"]["gold"],v["min"]["xp"],v["clanBossTickets"])==(14,20650,20000,0)
# Independent January 2025 labelled screenshots corroborate these captured
# preview rewards, including the 0/1 MIX range (not the probability).
for slot,mode,gold,xp,fuel,tokens in [
    (70,1,19050,14250,12,10),(72,1,7800,5850,7,3),
    (75,1,10350,7800,7,3),(78,1,13050,9750,7,3),
    (79,1,13800,10350,7,3),(80,1,14700,11100,7,3),
    (53,0,10600,8000,9,5),
]:
    v=capture['3'][str(slot)][mode]
    assert (v['min']['gold'],v['min']['xp'],v['battleCreditsCost'],v['firstClearRewardTokens'])==(gold,xp,fuel,tokens)
    assert v['min']['boxes']==[] and v['max']['boxes']==[25]
sw4=capture['0']['24'][0]
assert (sw4['min']['gold'],sw4['min']['xp'],sw4['battleCreditsCost'],sw4['max']['boxes'])==(1400,2900,3,[25])

for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:];names,classes,bodies=g.parse(abc)
 if "LocalCampaignTeam" not in classes:continue
 strings=g.string_ids(abc)
 assert all(f"{story}:{chapter}:{path}:{mission}" in strings for story,chapter,path,mission in map(key,rows))
 assert all(k in strings and v["layout"] in strings for k,v in registry.items())
 break
else:raise AssertionError("Missing compiled campaign evidence")
print(f"38 mission elements; {len(registry)} mission-specific visually reconstructed maps, stable native fallback; captured reward corroboration; no saved map rewrite.")
