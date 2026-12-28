"""Verify every authored item and native rank budget; no invented stats."""
import sys,re,math
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
import offline_arena_bots as b
from offline_catalog import catalog
profiles=b.profiles();db,_=b.records()
assert len(profiles)==6
assert [a[1] for a in b.ARCHETYPES]==[1,1,2,2,3,3]
assert all(len(p)>=120 for p in profiles)
for archetype,rows in zip(b.ARCHETYPES,profiles):
 name,element,recipe=archetype
 assert rows[0][0]==1 and rows[-1][1]==151
 assert all(db[i]['specialStatus']==10 for i,_,_ in rows[-1][3])
 assert rows[-1][0]>=140 and 850<=rows[-1][2]<=1000
 for rating,peak,weight,parts in rows:
  assert b.review(parts,element)==[rating,peak,weight,parts]
  for role,threshold,*ends in recipe:
   typ,idx=b.slot(role)
   for end in ends:
    assert db[end]['type']==typ
    chain=b.chain(end)
    assert all(db[i]['upgradeToItemID']==j for i,j in zip(chain,chain[1:]))
   for i,t,n in parts:
    if (t,n)==(typ,idx):assert any(i in b.chain(end) for end in ends)
# Explicit native PR constants and drone double weighting.
src=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/mobiles/BMItemData.as').read_text()
assert {int(t):int(v) for t,v in re.findall(r'MIN_POWER_RATING_TIER_(\d+):uint = (\d+);',src)}==b.PR_OFFSETS
native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/mobiles/BMPlayerData.as').read_text().split('public function getMechStructurePowerRatingPrecise',1)[1].split('public function getMechPowerRatingPrecise',1)[0]
assert native.count('_loc4_(param1.drone)')==2 and '/ 1000' in native
s=Path('scripts/LocalArenaBots.as').read_text();match=Path('scripts/LocalArenaMatch.as').read_text()
# Source policy and independent evaluation of all ranks/ratings/identities.
def caps(rank):
 rank=max(1,min(25,rank))
 if rank>=21:return [20+(25-rank)*7,30+(25-rank)*7,1+(25-rank)*3]
 if rank>=16:return [55+(20-rank)*6,70+(20-rank)*7,20+(20-rank)*5]
 if rank>=11:return [85+(15-rank)*6,105+(15-rank)*6,45+(15-rank)*6]
 if rank>=6:return [115+(10-rank)*6,135+(10-rank)*3,75+(10-rank)*7]
 return [145+(5-rank)*4,151,110+(5-rank)*5]
paint=list(map(int,re.search(r'PAINT:Array=\[([^]]+)\]',s).group(1).split(',')))
native_colors={int(i) for i in re.findall(r'colorsDB\[(\d+)\] =',Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as').read_text())}
assert len(set(paint))==len(paint) and all(1<=x<=21 and x in native_colors for x in paint)
assert 'dm.colorsDB.hasOwnProperty(want)' in s and 'visible?(painted?color:defaultColor):0' in s and 'dm.getItemIDPowerColorID(int(p[0]))' in s
assert 'score+=r.powerRating*r.weight*(type=="drone"?2:1)' in s
assert 'weight>Math.min(1000,dm.weightMax)' in s and '!OfflineCatalog.imported(id)' in s and 'r.isDeprecated' in s
assert 'parts=choose(dm,1);' in match and 'else {var valid:Object=LocalArenaGhost.validate' in match
assert 'LocalArenaLeague.select(state,dm,uint(state.sequence)+1)' in match
assert 'LocalArenaBots.choose(dm,slot,opponentSeed,int(opponentProgress),opponentLevel)' in match
assert 'dm.myPlayerData.getMechPowerRating' not in s and 'OfflineOpponents.make' not in s
assert 'LocalArenaGhost.localMirror' not in match and 'LocalArenaGhost.localMirror' not in s
league=Path('scripts/LocalArenaLeague.as').read_text()
assert r"/^BOT: ([A-Za-z]+)(?: \d+)?$/" in league
legacy=re.compile(r"^BOT: ([A-Za-z]+)(?: \d+)?$")
names=("Raven","Atlas","Copper","Echo","Nova","Valkyrie","Circuit","Granite")
for who in names:
 assert legacy.fullmatch(f"BOT: {who}").group(1)==legacy.fullmatch(f"BOT: {who} 123").group(1)==who

# Stable actual-rank roster independent of the player's items. This checks
# the complete 158-seed population under every future rank after progression.
for rank in range(1,26):
 lim=caps(rank)
 for seed in range(158):
  for slot in (1,2,3):
   strength=.35+.10*((seed+slot-1)%7)
   budget=lim[0]-((seed+slot-1)%3) if rank<=5 else math.floor(lim[2]+(lim[0]-lim[2])*strength+.5)
   which=(seed+slot-1)%6
   good=[r for r in profiles[which] if r[0]<=budget and r[1]<=lim[1]]
   assert good,(rank,seed,slot,budget)
   selected=good[-1];assert selected[0]<=lim[0] and selected[1]<=lim[1] and selected[2]<=1000
   if rank>=21:assert all(db[i]['specialStatus']<=2 for i,_,_ in selected[3])
   if rank==1:assert selected==profiles[which][-1] and all(db[i]['specialStatus']==10 for i,_,_ in selected[3])
# Captured rank bands, deterministic v1 migration and standard match outcomes.
import json,zipfile,copy
with zipfile.ZipFile('reports/capture.zip') as archive:
 table=json.loads(archive.read('original_capture_clean.json'))['initial']['general']['rankPerLadderProgressList']
legacy_rows={n:{'progress':1+i,'wins':i,'losses':2*i,'seed':i} for i,n in enumerate(names)}
rows=copy.deepcopy(legacy_rows)
for rank in range(1,26):
 band=[p for p in range(1,126) if table[p]==rank];lo,hi=band[0],band[-1]
 for j in range(6):
  serial=(rank-1)*6+j+1;key=f'{names[(serial-1)%8]}-A{serial:03d}'
  rows[key]={'progress':lo+math.floor((hi-lo)*j/5+.5),'wins':0,'losses':0,'seed':8+serial-1}
assert len(rows)==158 and len({r['seed'] for r in rows.values()})==158
assert all(rows[n]==legacy_rows[n] for n in names)
for rank in range(1,26):
 seeds=[v['seed'] for k,v in rows.items() if k not in names and table[v['progress']]==rank]
 assert len(seeds)==6 and {x%6 for x in seeds}==set(range(6))
def select(progress,sequence,last=None):
 dist={k:abs(table[v['progress']]-table[progress]) for k,v in rows.items()}
 pool=sorted(k for k,d in dist.items() if d==min(dist.values()))
 if len(pool)>1 and last in pool:pool.remove(last)
 return pool[(sequence*104729+table[progress]*15485863)%len(pool)]
for progress in range(1,126):
 last=None;seen=set()
 for sequence in range(1,25):
  chosen=select(progress,sequence,last)
  assert chosen!=last and table[rows[chosen]['progress']]==table[progress]
  seen.add(chosen);last=chosen
 assert len(seen)>=4,(progress,seen)
# ADMIN rank jumps do not rewrite any existing rival. Win/loss updates only
# its own persistent record and leaves all others unchanged.
original=copy.deepcopy(rows);chosen=select(119,1);assert table[rows[chosen]['progress']]==1
rows[chosen]['losses']+=1;rows[chosen]['progress']=max(1,rows[chosen]['progress']-1)
assert all(rows[k]==original[k] for k in rows if k!=chosen)
assert all(rows[n]==legacy_rows[n] for n in names)
assert 's.rivals={version:2,rows:rows}' in league and 'if(!prior&&s.history is Array)' in league
assert 'Number(sequence)*104729+Number(ownRank)*15485863' in league and 'return pool[slot]' in league and 'dm.getLadderRankByProgress(row.progress)!=ownRank' in league and 'LocalArenaPopulation.ready(int(row.seed),ownRank,now)' in league
assert 'if(pool.length>1&&s.history is Array&&s.history.length)' in league
assert 'id:Number=row.local?dm.userID:91000+row.seed' in league
assert 'item.isOnline=false' in league

# The compiler includes the generated original IDs and public bot helpers.
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
if len(sys.argv)>1:
 found=False
 for tag,_,data in g.read_swf(sys.argv[1])[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'LocalArenaBots' in {x[2] for x in names.values()}:
   assert {'LocalArenaBotData','getProfiles','getVariants','archetype','choose','validate','LocalArenaLeague','select'}<={x[2] for x in names.values()}
   found=True
 assert found,'missing compiled local bot helpers'
print(f'Arena bot roster: {sum(map(len,profiles))} original validated profiles, 6 archetypes, 158 stable identities × 3 slots, all 25 rank caps and migration/matching and {len(paint)} native paint IDs; no matching fallback needed.')
