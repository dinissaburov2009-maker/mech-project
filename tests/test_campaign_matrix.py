"""Exhaustive logical validation of the 228 native campaign slots x three modes.

This is not a playthrough or an original server-layout comparison. Verify that
chosen local layouts remain legal and every enemy can be reached, the captured
reward/cost row exists and each boss has exactly one native boss marker.
"""
import collections,csv,json,re,sys,zipfile
from collections import Counter,deque
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
from campaign_map_observations import layouts,paired_rows,TEAM_BOSS_CROSSMODE
from campaign_coverage import THEMES
manager=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
data=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as').read_text()
team=Path('scripts/LocalCampaignTeam.as').read_text()
codes=set(re.findall(r'missionMapObjectDB\["([A-Z0-9]+)"\]',data))
regular=collections.defaultdict(list)
pat=r'"rows":(\d+),\s*"columns":(\d+),\s*"startLocation":(\d+),\s*"layout":"([^"]+)"'
def parse_layout(s):
 r,c,st,l=re.search(pat,s).groups();return {'rows':int(r),'columns':int(c),'startLocation':int(st),'layout':l}
for diff,body in re.findall(r'_missionLayouts_regular\[(\d+)\]\.push\(\{(.*?)\}\);',manager,re.S):regular[int(diff)].append(parse_layout(body))
assert sum(map(len,regular.values()))==29
tutorial={int(i):parse_layout(body) for i,body in re.findall(r'_missionLayouts_tutorial\[(\d+)\] = \{(.*?)\};',manager,re.S)}
assert len(tutorial)==3
observed=layouts();counts=Counter();slots=[]
for slot,(typ,args) in enumerate(re.findall(r'this\.(createWorldMap(?:MissionLocationData|ItemBoxLocationData|CustomItemBoxLocationData))\((.*?)\);',manager)):
 if typ!='createWorldMapMissionLocationData':continue
 p=args.split(','); chapter=1 if len(p)<6 else THEMES[p[5]]; path='side' if len(p)>3 and p[3]=='false' else 'main';counts[(chapter,path)]+=1
 diff=int(p[6]) if len(p)>6 else 1
 boss='SUB_TYPE_MISSION_BOSS' in args
 slots.append((slot,chapter,path,counts[(chapter,path)],diff,boss))
assert len(slots)==76 and len([r for r in slots if r[-1]])==7
with zipfile.ZipFile('reports/capture.zip') as archive:
 capture=json.loads(archive.read('original_capture_clean.json'))['initial']['general']['campaignMissionsData']
# Parse the exact runtime constrained fallback constants rather than duplicating
# their coordinates manually in this test.
constrained={}
for chapter,number,mode,r,c,st,l in re.findall(r'if\((?:loc.chapterID==(\d+)&&)?loc.displayNumber==(\d+)&&mode==(\d+)\)return \{rows:(\d+),columns:(\d+),startLocation:(\d+),layout:"([^"]+)"\};',team):
 constrained[(int(chapter or 7),int(number),int(mode))]={'rows':int(r),'columns':int(c),'startLocation':int(st),'layout':l}
assert set(constrained)=={(7,7,0),(7,6,2),(3,4,0)}
assert constrained[(3,4,0)] in regular[1]  # Match count using an unchanged native template.
def mark(layout):
 groups=[x.split('_') for x in layout.split('|')];best=None;rank=-1
 for i,g in enumerate(groups):
  if g[0] in ('BS','B1','B2','B3'):return layout
  r=2 if g[0] in ('ME','M1','M2','M3') else 1 if g[0] in ('TK','T1','T2','T3','JP','J1','J2','J3') else -1
  if len(g)>1 and r>=0 and r>=rank:best=i;rank=r
 if best is None:return layout
 tile=groups[best].pop()
 if len(groups[best])==1:groups[best]=['BS',tile]
 else:groups.insert(best+1,['BS',tile])
 return '|'.join('_'.join(g) for g in groups)
def validate(layout,boss,case):
 r,c,st=map(layout.get,('rows','columns','startLocation'));cells={};enemy=set();blocked=set();bosses=0
 for group in layout['layout'].split('|'):
  kind,*pos=group.split('_');assert kind in codes and pos,(case,kind)
  for v in pos:
   v=int(v);assert 1<=v<=r*c and v not in cells,(case,v);cells[v]=kind
   if re.fullmatch(r'(?:[MTJ][123]|ME|TK|JP|B[123]|BS)',kind):enemy.add(v)
   if re.fullmatch(r'X(?:X|\d+)',kind):blocked.add(v)
   if re.fullmatch(r'(?:B[123]|BS)',kind):bosses+=1
 assert st not in cells and 1<=st<=r*c and enemy and bosses==int(boss),(case,st,bosses)
 q=deque([st]);seen={st}
 while q:
  v=q.popleft();x=(v-1)%c;y=(v-1)//c
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
   a,b=x+dx,y+dy
   if 0<=a<c and 0<=b<r:
    n=b*c+a+1
    if n not in seen and n not in blocked:seen.add(n);q.append(n)
 # Native checkIfMissionIsComplete requires both enemy and loot counts zero.
 loot={pos for pos,kind in cells.items() if kind in ('L1','L2','L3')}
 assert enemy|loot<=seen,(case,'unreachable mandatory cells',sorted((enemy|loot)-seen))
 return Counter(cells.values())
# Specific donor/recipient regression. The 3v3 Hard screenshot documents
# OD5 geometry, not the 2v2 balance. The two captured rows differ materially.
# Lock the actual recipient's cost/PR/reward and mode before simulating selection.
for story,expected in [(1,(6,6900,13800,3,96,1.5)),(3,(7,13050,9750,3,124,1.5))]:
 row=capture[str(story)]['78'][1]
 assert (row['battleCreditsCost'],row['min']['gold'],row['min']['xp'],row['firstClearRewardTokens'],row['enemyPowerRating'],row['difficultyMultiplier'])==expected
assert '1:7:main:5' not in observed and observed['3:7:main:5']['mode']==1
assert 'story:int=screen.storyID,n:int=count(story)' in team
assert 'getSpecificMissionDB(story,slot)' in team and 'screen.getBattleCreditsCost(slot,mode)' in team
assert 'mission.mechsStats=rows' in team and 'p.currentStoryID=story' in team
assert 'private static function count(story:int):int{return story==1?2:story==3?3:0;}' in team

late_evidence=json.loads(Path('data/original_campaign_map_crosschecks.json').read_text())
od8_evidence=json.loads(Path('data/original_od8_insane_evidence.json').read_text())
tally=Counter(); team_selected={}
assert 'var layoutStory:int=story==3?1:story;' in team
assert 'layout=observedLayout(story,loc,2);' in team and 'if(!layout)layout=observedLayout(story==1?3:1,loc,2);' in team
guard=team.split('if(loc&&loc.bossID&&loc.mainPath&&mode>=0&&mode<=2&&',1)[1].split('layout=observedLayout(story,loc,2);',1)[0]
assert {(int(a),'main',int(b)) for a,b in re.findall(r'loc.chapterID==(\d+)&&loc.displayNumber==(\d+)',guard)}==TEAM_BOSS_CROSSMODE
assert 'uint(loc.campaignID)+31*layoutStory+7*uint(loc.chapterID)' in team
for story in (0,1,3):
 for slot,chapter,path,number,diff,boss in slots:
  for mode in range(3):
   key=f'{story}:{chapter}:{path}:{number}';case=(key,mode)
   row=capture[str(story)][str(slot)][mode]
   assert row['battleCreditsCost']>=0 and row['min']['xp']>=0 and row['min']['gold']>=0 and row['firstClearRewardTokens']>=0 and row['enemyPowerRating']>=0 and row['difficultyMultiplier']>0,case
   lay=observed.get(key)
   if lay and ('mode' in lay and mode!=lay['mode'] or story==0 and slot<=2 and mode!=0):lay=None
   if lay: origin='observed'
   elif story in (1,3) and (team_lay:=observed.get(f'{3 if story==1 else 1}:{chapter}:{path}:{number}')) and ('mode' not in team_lay or team_lay['mode']==mode):
    lay=team_lay;origin='inferred_team_map_fallback'
   elif story in (1,3) and boss and (chapter,path,number) in TEAM_BOSS_CROSSMODE:
    donor=observed.get(key)
    if not donor or donor.get('mode')!=2:donor=observed[f'{3 if story==1 else 1}:{chapter}:{path}:{number}']
    assert donor['mode']==2
    lay=donor;origin='inferred_team_crossmode'
   elif story==0 and slot<=2:lay=tutorial[slot];origin='native_tutorial'
   elif story==0 and path=='main' and (chapter,number,mode) in constrained:lay=constrained[(chapter,number,mode)];origin='roster_constrained_fallback'
   else:
    layout_story=1 if story==3 else story
    lay=regular[diff][(slot+31*layout_story+7*chapter)%len(regular[diff])];origin='native_fallback'
   if key in ('1:2:main:7','3:2:main:7'):
    if mode==2:
     assert origin=='observed' and lay['mode']==2 and (lay['rows'],lay['columns'],lay['startLocation'])==(5,5,23)
     assert lay['layout']=='L1_1_2_4_5|X1_6_7_9_10|B3_8|SE1_11_15|M3_13|CB1_16_20|T3_17_19|XX_21_22_24_25'
    else:assert origin=='inferred_team_crossmode' and lay['mode']==2
   if key in ('1:5:main:8','3:5:main:8','1:6:main:11','3:6:main:11'):
    if mode==0:assert origin=='inferred_team_crossmode' and lay['mode']==2
    elif mode==1:assert origin==('observed' if story==3 else 'inferred_team_map_fallback') and lay['mode']==1
    else:assert origin==('observed' if story==1 else 'inferred_team_map_fallback') and lay['mode']==2
    if mode in (1,2):
     donor=observed['3:'+key[2:]]
     assert {k:v for k,v in lay.items() if k!='mode'}=={k:v for k,v in donor.items() if k!='mode'}
   if key in ('1:1:main:6','3:1:main:6','1:7:main:8','3:7:main:8'):
    if mode==2:
     assert origin=='observed' and lay['mode']==2
     expected=next(c for c in late_evidence['mode2_team_boss_candidates'] if any(f"{x['story']}:{x['chapter']}:{x['path']}:{x['mission']}"==key for x in c['locations']))
     assert (lay['rows'],lay['columns'],lay['startLocation'])==(expected['rows'],expected['columns'],expected['start'])
     assert lay['layout']==expected['proposed_layout']
    else:assert origin=='inferred_team_crossmode' and lay['mode']==2
   if story==0 and boss and 2<=chapter<=6:
    if mode==2:
     assert origin=='observed' and lay['mode']==2
     cc=Counter()
     for g in lay['layout'].split('|'):
      code,*cells=g.split('_');cc[code]+=len(cells)
     assert tuple(cc[x] for x in ('ME','TK','JP','BS'))=={2:(2,2,0,1),3:(2,2,1,1),4:(2,2,1,1),5:(2,4,0,1),6:(2,2,4,1)}[chapter]
    else:assert origin=='native_fallback'
   if key=='0:7:main:5':
    if mode==2:
     assert origin=='observed' and lay['mode']==2
     assert (lay['rows'],lay['columns'],lay['startLocation'])==(5,6,27)
     assert lay['layout']=='CA1_5_6|J2_4|T2_22|L1_1_2|M2_8|SI1_16_17_18|SI2_10_11_12|XX_25_26_29_30|SC1_19'
    else:assert origin=='native_fallback'
   if key=='0:7:main:8':
    if mode==2:
     assert origin=='observed' and lay['mode']==2
     assert (lay['rows'],lay['columns'],lay['startLocation'])==(7,9,59)
     assert lay['layout']==od8_evidence['proposed_layout']
     assert row['enemyPowerRating']==49 and row['difficultyMultiplier']==2.0
    else:assert origin=='native_fallback'
   if key=='1:7:main:5':
    if mode==1:
     assert origin=='inferred_team_map_fallback' and (lay['rows'],lay['columns'],lay['startLocation'])==(4,7,25)
     assert lay==observed['3:7:main:5']
    else:assert origin=='native_fallback' # hard-only screenshot is not other difficulties
   lay=lay.copy()
   if boss:lay['layout']=mark(lay['layout'])
   c=validate(lay,boss,case);tally[origin]+=1
   if story in (1,3):team_selected[(story,slot,mode)]=(origin,lay)
   if origin=='roster_constrained_fallback' and number==7:assert c['M3']==3 and c['T3']==2 and c['J3']==2 and sum(n for k,n in c.items() if k.startswith('C'))==2
   if origin=='roster_constrained_fallback' and number==6:assert c['M2']==3
   if origin=='roster_constrained_fallback' and chapter==3:assert number==4 and c['TK']==6 and sum(n for k,n in c.items() if re.fullmatch(r'(?:[MTJ][123]|ME|TK|JP)',k))==6
assert sum(tally.values())==684 and tally['observed']==166+3*len(list(paired_rows())) and tally['inferred_team_map_fallback']>0
shared_fallbacks=0
for slot,chapter,path,number,diff,boss in slots:
 for mode in range(3):
  a,b=team_selected[(1,slot,mode)],team_selected[(3,slot,mode)]
  if a[0]==b[0]=='native_fallback':
   assert a[1]==b[1],(slot,mode,'unobserved team geometry differs')
   shared_fallbacks+=1
assert tally['inferred_team_crossmode']==16
assert shared_fallbacks==122-3*len(list(paired_rows()))//2-8
print(f'{shared_fallbacks} unobserved 2v2/3v3 mode/location pairs share a stable native fallback; not recovered original maps.')
opp=Path('scripts/OfflineOpponents.as').read_text()
assert 'if(tile>0)element=tile;' in opp
assert 'else if(story==3&&element==0)element=LocalCampaignTeam.observedElement(1,mission);' in opp
# Campaign generation must use captured PR and difficulty, not rescale to
# the player's own build. Prove the active catalog supports all team windows.
from offline_catalog import catalog
from offline_vehicles import power_rating
active=collections.defaultdict(list)
for record in catalog()[0]:
 if not record['isDeprecated'] and record['specialStatus'] in (0,1,2,3,4,10):
  active[(record['type'],power_rating(record))].append(record)
for story,expected in [(1,(14,100)),(3,(50,130))]:
 ratings=set()
 for slot,*_ in slots:
  modes=capture[str(story)][str(slot)]
  assert len({v['enemyPowerRating'] for v in modes})==1,(story,slot)
  assert modes[1]['difficultyMultiplier']==1.5 and modes[2]['difficultyMultiplier']==2.0,(story,slot)
  assert 0.67<=modes[0]['difficultyMultiplier']<=1.125,(story,slot)
  ratings.add(modes[0]['enemyPowerRating'])
 assert (min(ratings),max(ratings))==expected
 for rating in ratings:
  for element in (1,2,3):
   for kind in ('torso','leg','sideWeapon','topWeapon'):
    assert any(r['damageType'] in (0,element) for pr in range(rating-3,rating+1)
               for r in active[(kind,pr)]),(story,rating,element,kind)
print('Captured team PR ranges and all typed catalog windows covered; exact Normal/Hard/Insane multipliers retained.')
print('All 684 local campaign combinations have valid layout occupancy, reachable enemies, one boss where required and captured economy rows:',dict(tally))
