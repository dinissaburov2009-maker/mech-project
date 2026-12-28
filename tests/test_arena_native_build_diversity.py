"""Exact imported catalog and lower/mid-rank source-policy oracle; not Android combat.
Top rank 1–5 now use coherent meta family generation; see test_arena_meta_roster.py.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
from offline_arena_bots import *

from collections import Counter
import math, json, zipfile
db,_=records();P=profiles();V=[dict(a) for a in variants()]
with zipfile.ZipFile("reports/capture.zip") as z:
 table=json.loads(z.read("original_capture_clean.json"))["initial"]["general"]["rankPerLadderProgressList"]
band={r:[i for i in range(1,126) if table[i]==r] for r in range(1,26)}
def caps(rank):
 if rank>=21:return [20+(25-rank)*7,30+(25-rank)*7,1+(25-rank)*3]
 if rank>=16:return [55+(20-rank)*6,70+(20-rank)*7,20+(20-rank)*5]
 if rank>=11:return [85+(15-rank)*6,105+(15-rank)*6,45+(15-rank)*6]
 if rank>=6:return [115+(10-rank)*6,135+(10-rank)*3,75+(10-rank)*7]
 return [145+(5-rank)*4,151,110+(5-rank)*5]
def roll(seed,slot,salt):
 x=((seed+1)*2654435761+slot*2246822519+salt*3266489917)&0xffffffff
 x^=(x<<13)&0xffffffff;x^=x>>17;x^=(x<<5)&0xffffffff
 return x&0x7fffffff
def budget(rank,actual,seed,slot):
 lim=caps(rank);q=seed+slot-1;s=.35+.10*(q%7)
 wanted=lim[0]-q%3 if rank<=5 else math.floor(lim[2]+(lim[0]-lim[2])*s+.5)
 return min(actual,wanted)
def retained(rank,seed,progress,level):
 inferred=max(progress,min(125,math.ceil((level-1-seed%7)/1.9)))
 earned=min(rank,table[inferred])
 return max(1+((rank-1)//5)*5,rank-1,earned)
# Native power, type, mask and stats packed once for tight audit loops.
R={i:(power(r),r["weight"],r["HPBase"],r["energyBase"],r["energyAddon"],r["heatBase"],r["heatAddon"],r["costEnergy"],r["costHeat"],sum(1<<(x-1) for x in resistance_mask(r)),r["stepsPerJump"],jump_weapon(r),r["chainID"],r["damageType"],r["type"]) for i,r in db.items() if r["specialStatus"] in PR_OFFSETS}
def valid(parts,bud,cap):
 w=score=hp=e=regen=h=cool=maxe=maxh=0;mask=0;jump=True;fire=False;seen=set();weapon=False
 for id,typ,idx in parts:
  item=R[id]
  if item[14]!=typ or item[0]>cap or (typ,idx) in seen:return False
  seen.add((typ,idx));w+=item[1];score+=item[0]*item[1]*(2 if typ=="drone" else 1)
  if typ=="module":
   if mask&item[9]:return False
   mask|=item[9]
  if typ=="leg":jump=item[10]>0
  fire=fire or item[11]
  if typ in ("torso","leg","module"):
   hp+=item[2];e+=item[3];regen+=item[4];h+=item[5];cool+=item[6]
  elif typ in ("sideWeapon","topWeapon","drone"):
   weapon=weapon or typ!="drone";maxe=max(maxe,item[7]);maxh=max(maxh,item[8])
 return (jump or not fire) and ("torso",0) in seen and ("leg",0) in seen and weapon and hp>0 and w<=1000 and score<=bud*1000 and maxe<=e and maxh<=h and 2*maxe<=e+regen and 2*maxh<=h+cool
# Precomputed lookup: exact chain terminal or strongest eligible existing record.
from functools import lru_cache
@lru_cache(maxsize=None)
def atpower(ids,p):
 for id in reversed(ids):
  if R[id][0]<=p:return id
 return None
def pick(seed,slot,rank,progress=None,level=0,retention=True):
 if progress is None:progress=band[rank][-1]
 lim=caps(rank);rt=retained(rank,seed,progress,level) if retention else rank
 bud=budget(rt,lim[0],seed,slot);which=(seed+slot-1)%6
 row=next(r for r in reversed(P[which]) if r[0]<=bud and r[1]<=lim[1])
 result=[list(x) for x in row[3]]
 assert valid(result,bud,lim[1])
 for i,p in enumerate(row[3]):
  code=role_code(p[1],p[2]);ls=V[which].get(code)
  if not ls or roll(seed,slot,100+code+which*71)%100>=68:continue
  old=R[p[0]];first=roll(seed,slot,200+code+which*71)%len(ls)
  for attempt in range(min(3,len(ls))):
   ch=ls[(first+attempt)%len(ls)];alt=atpower(tuple(ch),old[0])
   if not alt:continue
   cand=R[alt]
   if cand[12]==old[12] or cand[14]!=old[14] or cand[0]<old[0]-6:continue
   if p[1] in ("sideWeapon","topWeapon","drone") and cand[13]!=old[13]:continue
   result[i]=[alt,p[1],p[2]]
   if valid(result,bud,lim[1]):break
   result[i]=list(p)
 assert valid(result,bud,lim[1])
 return tuple(tuple(x) for x in result),row,bud

import re
source=Path("scripts/LocalArenaBots.as").read_text()
league=Path("scripts/LocalArenaLeague.as").read_text()
cohorts=json.loads(re.search(r"VIRTUAL_COUNTS:Array=(\[[^;]+\])",league)[1])
assert len(cohorts)==25 and sum(cohorts)==4842
def pophash(seed,day,salt):
 n=(seed*48271+day*196613+salt*104729+1)%2147483647
 return n*48271%2147483647
def stride(c):
 x=97
 while math.gcd(x,c)!=1:x+=1
 return x
seed_rank={}
for seed in range(8):seed_rank[seed]=table[max(1,min(125,1+2*(seed-3)))]
for rank in range(1,26):
 for j in range(6):seed_rank[8+(rank-1)*6+j]=rank
prefix=0;first=158
for rank,c in enumerate(cohorts,1):
 quota=(prefix+c)*2342//4842-prefix*2342//4842
 for j in range(quota):seed_rank[first+(pophash(rank,0,9)%c+j*stride(c))%c]=rank
 prefix+=c;first+=c
seeds=sorted(seed_rank)
assert len(seeds)==2500 and len(set(seeds))==2500
# Audit every actual initial identity + three slots as it progresses through
# every future rank. Distinct build is real native item IDs+equipment slots.
metrics=[]
for rank in range(25,5,-1):
 c=Counter();base=Counter();chains=Counter();changes=0;maxpr=0;meanpr=0;actual=Counter();teams=set()
 for seed in seeds:
  team=[]
  for slot in (1,2,3):
   a,r,bud=pick(seed,slot,rank);team.append(a);c[a]+=1;base[tuple(tuple(x) for x in r[3])]+=1
   chains[tuple((R[i][12],typ,n) for i,typ,n in a)]+=1
   changes+=a!=tuple(tuple(x) for x in r[3]);q=math.ceil(sum(R[i][0]*R[i][1]*(2 if t=="drone" else 1) for i,t,n in a)/1000);maxpr=max(maxpr,q);meanpr+=q
   if rank==1:assert all(R[i][0]==151 for i,t,n in a)
   if rank>=21:assert all(R[i][0]<=caps(rank)[1] for i,t,n in a)
   if seed_rank[seed]==rank:actual[a]+=1
  assert len(set(team))==3
  assert len({R[i][13] for k in team for i,typ,idx in k if typ in ("sideWeapon","topWeapon","drone")})>=2
  teams.add(tuple(team))
 assert sum(c.values())==7500
 assert len(c)>len(base) and len(chains)>len(base)//2
 if rank in (1,5,10,15,20):assert len(teams)==2500
 metrics.append(dict(rank=rank,original=len(base),unique=len(c),chainMixes=len(chains),maxRepeat=max(c.values()),changed=changes,meanPR=round(meanpr/7500,2),maxPR=maxpr,currentUnique=len(actual),currentChoices=sum(actual.values()),uniqueTeams=len(teams)))
 print(metrics[-1],flush=True)
# Original native roster recipes and every imported alternative chain legal.
for which,rows in enumerate(V):
 for code,choices in rows.items():
  assert 1<=len(choices)<=6
  for ids in choices:
   assert ids==chain(ids[-1]) and db[ids[-1]]["specialStatus"]==10
   assert all(db[a]["upgradeToItemID"]==b for a,b in zip(ids,ids[1:]))
   assert len(set(ids))==len(ids)
for rows in P:
 assert all(legal_equipment(r[3],db) for r in rows)
# Demotion keeps the strongest-earned preference one rank within the same
# five-rank band, while actual rank caps remain hard validation constraints.
ordinarySame=retainedSame=0;demotion=0
for oldrank in range(6,25):
 newrank=oldrank+1;oldprogress=band[oldrank][-1];newprogress=band[newrank][-1]
 for seed in seeds[::10]:
  level=1+math.floor(oldprogress*1.9)+seed%7
  for slot in (1,2,3):
   old,_,_=pick(seed,slot,oldrank,oldprogress,level)
   ordinary,_,_=pick(seed,slot,newrank,newprogress,0)
   keep,_,bud=pick(seed,slot,newrank,newprogress,level)
   ordinarySame+=old==ordinary;retainedSame+=old==keep;demotion+=1
   assert valid(keep,bud,caps(newrank)[1]) and bud<=caps(newrank)[0]
assert retainedSame>=ordinarySame
assert "LocalArenaBotData.getVariants(which)" in source
assert "if(noJump&&fireJump)return false;" in source and "(resistMask&mask)!=0" in source
assert "var retained:int=retainedBuildRank" in source and "Math.min(actualCap,wanted)" in source
assert "candidate.chainID==old.chainID" in source and "candidate.powerRating<power-6" in source
assert "candidate.damageType!=old.damageType" in source
assert "if(validate(dm,result,budget,cap))break;" in source
print("PASS",sum(m["currentChoices"] for m in metrics),"actual roster slot choices;",150000,"lower/mid future-rank slot choices; demotions",demotion,"ordinary retained",ordinarySame,"earned retained",retainedSame,flush=True)
