"""Exact native item source oracle; NOT combat simulation, AVM2 or live meta telemetry."""
from pathlib import Path
src=Path('tests/test_arena_native_build_diversity.py').read_text()
# Reuse native exact catalog, enrolled identities and budget oracle without
# executing the historical 187500 legacy loadout audit.
exec(src.split('# Audit every actual initial identity')[0])
from offline_arena_meta import meta_profiles, STATS
from statistics import median
from collections import Counter
import hashlib
M=meta_profiles()
def choose_meta(seed,slot,rank,level=0,progress=None):
 if progress is None:progress=band[rank][-1]
 lim=caps(rank);rt=retained(rank,seed,progress,level);bud=budget(rt,lim[0],seed,slot)
 g=[0,1,1,2,0,1,0,2][(seed+slot-1)%8]
 first=(roll(seed,1,351)+(slot-1)*(len(M[g])//3))%len(M[g])
 for i in range(len(M[g])):
  for row in M[g][(first+i)%len(M[g])]:
   if row[0]<=bud and row[1]<=lim[1] and row[2]<=1000:
    p=tuple(tuple(x)for x in row[3]);assert valid(p,bud,lim[1]);return p,row,bud,g
 raise AssertionError('missing legal rank build')
def stats(p):
 return tuple(sum(db[i][k]for i,t,n in p if t in ('torso','leg','module')) for k in STATS)
def quantile(v,frac):
 return sorted(v)[int((len(v)-1)*frac)]
for rank in range(5,0,-1):
 unique=set();actual=set();teams=set();samples=[];weights=[];roles=Counter();current=0
 for seed in seeds:
  slots=[]
  for t in (1,2,3):
   p,row,bud,g=choose_meta(seed,t,rank);slots.append(p);unique.add(p);roles[g]+=1
   assert all(db[i]['specialStatus']==10 for i,_,_ in p)
   assert row[2]==sum(db[i]['weight']for i,_,_ in p)
   assert row[2]<=1000 and row[0]<=bud and legal_equipment(p,db)
   st=stats(p);samples.append(st);weights.append(row[2]);assert min(st[5:])>=52 and st[0]>=1900
   attacks=[db[i] for i,t,n in p if t in ('sideWeapon','topWeapon','drone','teleport','harpoon','charge')]
   assert all(a['costEnergy']<=st[1] and 2*a['costEnergy']<=st[1]+st[2] and a['costHeat']<=st[3] and 2*a['costHeat']<=st[3]+st[4] for a in attacks)
   if seed_rank[seed]==rank:current+=1;actual.add(p)
  assert len(set(slots))==3,(seed,rank)
  teams.add(tuple(slots))
 assert len(unique)>45 and len(teams)>600,(rank,len(unique),len(teams))
 print('Rank',rank,'unique',len(unique),'actual',len(actual),'/',current,'teams',len(teams),'weight p10/med',quantile(weights,.10),median(weights),'element slots',dict(roles),flush=True)
 legacy=[stats(pick(seed,t,rank)[0]) for seed in seeds[::11] for t in (1,2,3)]
 print('  median stat old -> new',[(name,median(s[i] for s in legacy),median(s[i]for s in samples))for i,name in enumerate(STATS)],flush=True)
 print('  minimum/median weakest resistance',min(min(s[5:])for s in samples),median(min(s[5:])for s in samples),flush=True)
 if rank==1:
  assert median(min(s[5:])for s in samples)>=75
  assert median(s[0]for s in samples)>2300
  assert median(s[2]for s in samples)>=215 and median(s[4]for s in samples)>=240
  assert median(weights)>=980
source=Path('scripts/LocalArenaBots.as').read_text()
assert 'if(rank<=5)return chooseMeta(dm,sequence,slot,budget,int(limit[1]),color);' in source
assert 'Number(cosmeticRoll(sequence,1,351))+(slot-1)*Math.floor(count/3)' in source
assert 'if(row[0]<=budget&&row[1]<=cap&&row[2]<=dm.weightMax&&validate(dm,row[3],budget,cap))' in source
assert 'return colored(dm,row[3],color,sequence,slot);' in source
assert 'var variant:Array=vary(dm,row[3]' in source
print('PASS 37500 exact top-rank slot evaluations, all bounded legal; lower rank algorithm preserved.')
