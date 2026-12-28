"""Source-reviewed local top-rank roster. No official roster or win-rate claims.

Curated weapon roles follow public SuperMechs forum meta discussions; all exact
item data, upgrade IDs and Workshop legality come from the captured ItemCache.
The optimizer treats physical, heat and energy as different archetypes.
"""
import math
from collections import Counter
from functools import lru_cache
from itertools import combinations_with_replacement
from offline_arena_bots import records, review, power, legal_equipment, resistance_mask

# (element, description, torsos, legs, side, top, drone, utility).
# Deliberate fixed weapon synergies rather than arbitrary independently swapped weapons.
RECIPES = (
 (1,"dual Spartan resistance breaker",(40445,40885),(41557,41565),(40189,41621,41621),(40237,40237),40333,(41221,40357)),
 (1,"low energy physical close",(40445,40045),(41557,41565),(40125,40189,41621,41621),(40237,),40333,(41221,40357)),
 (1,"physical scope kite",(40445,40885),(41557,40077),(40141,40189,41621),(40269,40285),40333,(41221,40357)),
 (1,"short physical pressure",(40445,40885),(41557,41565),(41509,40189,41621,41621),(40285,),40333,(41221,40357)),
 (1,"armored energy-free Claw",(40045,40037),(40085,),(40125,41621,41621,40205),(40237,),40309,(40357,)),
 (2,"dual Magma Blast damage hugger",(40445,40413),(41565,41557),(40557,40557,40517,41653),(40741,),40765,(41221,40813)),
 (2,"heat close HeronMark Polisher",(40445,40413),(41565,41557),(40517,41533,40557,41653),(40741,),40765,(41221,40813)),
 (2,"heat pressure double Desolation",(40445,40413),(41565,41557),(40629,41653,41653),(40677,40677),40765,(41221,40813)),
 (2,"heat scope mobility",(40445,40413),(41565,41557),(40629,41389,41653),(40709,40741),40765,(41221,40813)),
 (2,"heat hybrid pressure",(40445,40413),(41565,41557),(40557,40613,41653),(40741,),40765,(41221,40813)),
 (2,"energy-free heat damage",(40445,40045),(41565,41557),(40557,40565,41653),(40677,),40757,(40813,)),
 (3,"dual Valiant sniper",(40885,40445),(41573,41565),(41085,41069,41661),(41109,41109),41165,(41221,41237)),
 (3,"energy close dual UPC",(40885,40445),(41573,41565),(41085,41085,41069,41661),(41149,),41293,(41221,41237)),
 (3,"energy hybrid counter",(40885,40445),(41573,41565),(41053,41085,41661),(41149,41109),41165,(41221,41237)),
 (3,"dual Bunker damage",(40885,40445),(41573,41565),(41021,41021,41069,41661),(41149,),41165,(41221,41237)),
 (3,"energy scope mobility",(40885,40445),(41573,41565),(41085,41069,41661),(41133,41149),41165,(41221,41237)),
)
STATS=("HPBase","energyBase","energyAddon","heatBase","heatAddon","resist1","resist2","resist3")
RESOURCE=(41581,41541,41525,40365,41245,40821,41253,40829,41517)
RESISTANCE=((),(41605,),(41597,),(41589,),(41605,41597),(41605,41589),(41597,41589),(41605,41597,41589),(41613,),(40397,),(40381,40845,41269),(40381,41597,41589),(41605,40845,41589),(41605,41597,41269))
# module profiles: balance, physical resistance/bulk, heat-cooling, energy-regeneration.
STYLES=((1,.95,1,1,1,1,1,1),(1.2,.82,.9,.95,1,1.35,.9,.9),
        (.95,.85,.85,1.15,1.4,.95,1.3,.85),(.95,1.15,1.4,.85,.85,.95,.85,1.3))
def sumstats(db,ids):
 return tuple(sum(db[i][k] for i in ids) for k in STATS)
def native_parts(torso,leg,side,top,drone,utility,mods,db):
 return [[torso,'torso',0],[leg,'leg',0],*[[v,'sideWeapon',i+1]for i,v in enumerate(side)],*[[v,'topWeapon',i+1]for i,v in enumerate(top)],[drone,'drone',0],*[[v,db[v]['type'],0]for v in utility],*[[v,'module',i+1]for i,v in enumerate(mods)]]
@lru_cache(maxsize=1)
def module_sets():
 db,_=records(); result=[]
 for res in RESISTANCE:
  for count in range(max(0,5-len(res)),9-len(res)):
   for other in combinations_with_replacement(RESOURCE,count):
    if max(Counter(other).values(),default=0)>4:continue
    mods=tuple(res)+other
    weight=sum(db[i]['weight'] for i in mods)
    if not 125<=weight<=355:continue
    if len(set(j for i in res for j in resistance_mask(db[i])))!=sum(len(resistance_mask(db[i])) for i in res):continue
    stats=sumstats(db,mods)
    result.append((weight,stats,mods))
 return result
def score(stats,style,energyfree):
 hp,e,er,h,hr,r1,r2,r3=stats
 # Diminishing returns; low defense/recovery is much more harmful than
 # adding a little already-excess capacity. Deliberate energy-free builds
 # weight heat and armor more, but still need utility/drone costs.
 def sat(v,cap):return min(v,cap)+max(0,v-cap)*.12
 terms=(sat(hp,2850)*.20,sat(e,650)*(.06 if energyfree else .23),
        sat(er,290)*(.12 if energyfree else .66),sat(h,650)*.24,
        sat(hr,315)*.70,sat(r1,130)*1.58,sat(r2,120)*1.50,sat(r3,120)*1.50)
 return sum(a*b for a,b in zip(terms,style))+min(r1,r2,r3)*1.25
@lru_cache(maxsize=1)
def meta_profiles():
 db,_=records(); grouped=[[],[],[]]
 budgets=list(range(143,162,2))
 for element,name,torsos,legs,side,top,drone,utility in RECIPES:
  # Two authored body/leg pairings and one optional utility choice per family
  # diversify rather than rolling unrelated primary weapons.
  choices=[(torsos[0],legs[0],utility),(torsos[-1],legs[-1],utility)]
  if len(utility)==2:choices.append((torsos[0],legs[-1],utility[:1]))
  for body,foot,util in dict.fromkeys(choices):
   core=native_parts(body,foot,side,top,drone,util,(),db)
   assert all(db[i]['specialStatus']==10 for i,t,n in core)
   if not legal_equipment(core,db):continue
   baseWeight=sum(db[i]['weight'] for i,t,n in core)
   baseStats=sumstats(db,[i for i,t,n in core if t in ('torso','leg')])
   attacks=[db[i] for i,t,n in core if t in ('sideWeapon','topWeapon','drone','teleport','harpoon','charge')]
   maxE=max(w['costEnergy'] for w in attacks);maxH=max(w['costHeat'] for w in attacks)
   energyfree=sum(w['costEnergy'] for w in attacks)<=100
   # Rows kept for each budget and build style; no all-rank single optimum.
   best=[[None for _ in budgets] for _ in STYLES]
   for mw,ms,mods in module_sets():
    w=baseWeight+mw
    if not 850<=w<=1000:continue
    pr=math.ceil(151*(w+db[drone]['weight'])/1000)
    if pr>budgets[-1]:continue
    stats=tuple(a+b for a,b in zip(baseStats,ms)); hp,e,er,h,hr,r1,r2,r3=stats
    # Guard all roles including native utility, legal weight and meaningful
    # recovery/HP. Some niche energy-free designs trade energy for heat/HP.
    if min(r1,r2,r3)<52 or hp<1900 or h<max(maxH,305) or hr<145:continue
    if e<max(maxE,110 if energyfree else 245) or er<(75 if energyfree else 145):continue
    if maxE*2>e+er or maxH*2>h+hr:continue
    for si,style in enumerate(STYLES):
     v=score(stats,style,energyfree)
     # Tie break by native item IDs; no PR advantage hidden from matcher.
     for bi,budget in enumerate(budgets):
      if pr>budget:continue
      old=best[si][bi]
      if old is None or v>old[0]:best[si][bi]=(v,mods)
   for si,rows in enumerate(best):
    unique={}
    for bi,x in enumerate(rows):
     if x is None:continue
     parts=native_parts(body,foot,side,top,drone,util,x[1],db)
     result=review(parts,element)
     assert result is not None and result[0]<=budgets[bi]
     assert all(db[i]['specialStatus']==10 for i,t,n in parts)
     unique[tuple(tuple(p) for p in parts)]=result
    ordered=sorted(unique.values(), key=lambda row:row[0],reverse=True)
    if ordered: grouped[element-1].append(ordered)
 assert min(map(len,grouped))>=10
 return grouped
