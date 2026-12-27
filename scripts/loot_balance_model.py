"""Deterministic, evidence-calibrated OFFLINE item-by-item loot model.

This is not a reconstruction of original hidden item odds. Exact ItemCache
IDs, stats and eligibility plus observed aggregate rarity probabilities are
inputs. Role-aware strength and per-item weights are explicit design estimates.
"""
from collections import Counter, defaultdict
from pathlib import Path
import csv, json, math, statistics, random
from offline_catalog import catalog, drop_pools, EQUIPMENT

TIER_NAMES=('Common','Rare','Epic','Legendary')
CATEGORY_PRIOR={'torso':.13,'leg':.12,'sideWeapon':.28,'topWeapon':.14,'drone':.12,'module':.16,'utility':.05}
# Rarity and number of equipment cards stay exactly as the existing reviewed
# local economy unless separately documented. Multi-card counts are weighted.
# Context-specific rarity strength coefficient: early useful items shouldn't
# be suppressed too strongly. Legend power differentiation is deliberately
# bounded: a desired meta part isn't made practically unobtainable.
TIER_PRESSURE=(.20,.32,.76,1.30)
# Native Silver Box promises a chance of Epic; exact free/timed odds absent.
# Small local tail uses original campaign MIX observation as a conservative
# proxy, retaining the already reviewed common/rare relative share.
FREE_EPIC_SHARE=.015
CONFIG={'version':7,'strict_legendary_cap_factor':.94,'strict_legendary_ratio_limit':.95,'category_count_blend':.60,'premium_L_D_fraction':.44,
        'factory20_natural_epic_transformable_fraction':.65,'free_epic_share':FREE_EPIC_SHARE,
        'pressure':TIER_PRESSURE,'min_weight':.48,'max_weight':1.90,
        'special_id6_epic_item':25656,'special_id6_epic_share':.03}
# Evidence anchors are relative usefulness estimates, not measured drop
# probabilities. Recent player testimony ranks these highly; the entire
# catalogue still receives the independent native-stat/chain evaluation.
# Lower-start items remain accessible even when their final form is meta.
META_END={
 'Platinum Plating':.90,'Overload Preventor':.93,'Quad Core Booster':.96,
 'Combined Engine Unit':.84,'Maximum Protector':.85,'Defence Matrix':.92,
 'Platinum Fortress':.87,'Plasma Fortress':.86,'Energy Fortress':.86,
 'Molten Platinum Vest':.94,'Lightning Platinum Vest':.90,
 'Hardened Platinum Vest':.80,'Nightmare':.82,
 'The Claw':.78,'Sparked Runners':.85,'Massive Lava Feet':.78,
 'Massive Stone Feet':.78,'Massive Shocker Feet':.78,
 'Dark Eagle':.86,'Falcon':.85,'Selfish Guardian':.89,'Solar Torch':.88,
 'Hybrid Heat Cannon':.91,'Space Invader':.88,'Swoop':.95,
 'Unstable Power Cell':.92,'Valiant Sniper':.93,'Unreliable Guardian':.85,'Rail Gun':.86,
 'Damaged Armor Annihilator':.97,'Fructured Basalt Annihilator':.96,'Broken Blizzard Annihilator':.95,
 'Platinum Grappling Hook':.82,'Shocking Grappling Hook':.82,'Flaming Grappling Hook':.82,
 'Advanced Teleporter':.80,'Basic Teleporter':.75,
 'Red Rain':.79,'Burning Shower':.81,'Spartan Carnage':.85,'Bunker Shell':.80,
 'Sacrifice Cannon':.78,'Nightfall':.78,'Frantic Brute':.83,'Malice Beam':.74,
 'Rock Recoiler':.77,'Magma Recoiler':.76,'Lightning Recoiler':.76,
 'Vandal Rage':.74,'Electrolyte':.67,'Face Shocker':.72,
}
EARLY_STAPLES={'Frantic Brute':.72,'Malice Beam':.70,'Corrupt Light':.70,'Rock Recoiler':.74,'Nightfall':.70,'Desolation':.68,'DawnBlaze':.68,'Massive Lava Feet':.70,'Massive Stone Feet':.70,'Massive Shocker Feet':.70,'Windigo':.72,
               'Nightmare':.84,'Sith':.74,'Naga':.72,'Magma Recoiler':.74,'Lightning Recoiler':.74,'Hot Flash':.68,'Charge Engine':.68,'Basic Teleporter':.70,'Energy Engine':.73,'Heat Engine':.73}
# Dated community observations of comparatively underused top-rank items;
# never label them useless because they can still be good niche choices.
# Caps are soft and only on the late-use component.
META_SOFT_CAP={'Purifier':.65,'Desert Fury':.62,'Reckless Beam':.62,'BackBreaker':.68}
META_SOURCES=[
 'https://community.supermechs.com/topic/12343-best-items-of-every-category/',
 'https://community.supermechs.com/topic/11059-torsos/',
 'https://community.supermechs.com/topic/10267-which-items-should-i-keep-what-physical-side-weapons-are-best-to-get/',
 'https://community.supermechs.com/topic/10304-which-drone-should-i-use/',
 'https://community.supermechs.com/topic/9498-please-help-me-manage-my-mechs-weight-limit/',
 'https://community.supermechs.com/topic/10406-why-do-these-phy-weapons-based-off-of-ene-drainers-and-heat-boilers-weapon-suck-so-much/',
 'https://community.supermechs.com/topic/10265-special-offer-which-one-should-i-consider-getting-and-why/',
 'https://community.supermechs.com/topic/12368-help-the-noob/',
 'https://www.reddit.com/r/SuperMechs/comments/1ibc0x2/',
 'https://www.reddit.com/r/SuperMechs/comments/1tasf1z/',
 'https://www.reddit.com/r/SuperMechs/comments/1ru8nto/',
]

def category(item):
 return 'utility' if item['type'] in ('charge','teleport','harpoon') else item['type']

def role(item):
 t=item['type'];return (t,item['damageType']) if t in ('sideWeapon','topWeapon','drone') else (t,item['subType']) if t=='module' else (t,'all')

def clamp(x,a,b):return max(a,min(b,x))

def native_range(row, max_distance=9):
 # Native rangeBase is exclusive. BMToolTip/BMScreenBattle compute minimum base+1, maximum base+addon.
 return max(1,row['rangeBase']+1),min(max_distance,row['rangeBase']+row['rangeAddon'])

def utility(row):
 """Role-specific proxy in stat-equivalent units, not a battle simulator.
 Uses all combat-bearing fields from the native serialized format; costs,
 damage range, limited uses, support and weight are bounded appropriately.
 Returns 3 archetypes to prevent a narrow one-number ranking from favoring
 physical DPS over heat/energy or tank/mobility roles.
 """
 t=row['type'];hp=row['HPBase']+row['HPAddon'];ec=row['energyBase'];er=row['energyAddon'];hc=row['heatBase'];hr=row['heatAddon'];w=row['weight']
 resist=[row[f'resist{i}'] for i in (1,2,3)];dmg=max(0,row['damageBase']+.5*row['damageAddon']);spread=max(0,row['damageAddon'])
 hd=row['damageHeat'];ed=row['damageEnergy'];hcap=row['damageHeatBase'];hrec=row['damageHeatAddon'];ecap=row['damageEnergyBase'];erec=row['damageEnergyAddon']
 uses=row['uses'];lo,hi=native_range(row);coverage=max(1,hi-lo+1)
 repeat=1 if uses==0 else .74+.26*min(uses,5)/5
 # Actual firing availability: close/mid/long scenarios. Very high damage
 # restricted to the last arena tile should not outrank a versatile weapon
 # by damage alone; a dedicated melee or sniper build remains viable.
 distances=((.17,.23,.21,.15,.10,.07,.045,.020,.005),(.08,.15,.23,.22,.14,.10,.06,.015,.005),(.03,.07,.13,.20,.21,.16,.12,.055,.025))
 reaches=[sum(dist[lo-1:hi]) if hi>=lo else 0 for dist in distances];reach=.65*statistics.mean(reaches)+.35*max(reaches)
 availability=.24+.76*max(.015,reach)**.72
 if t=='teleport':availability=1.0 # native teleport selects a legal board tile, not a weapon range
 mov=min(4,abs(row['push']))*10+min(4,abs(row['pushSelf']))*7+max(0,coverage-1)*7
 # Shield-related fields are zero for most available equipment; include them
 # rather than making an undocumented assumption if a valid record has them.
 block=max(0,row['absorbRatio'])*.8-max(0,row['energyPerBlock']+row['heatPerBlock'])*.12-max(0,row['HPPerBlock'])*.05
 results=[]
 for emphasis in ('balanced','heat','energy'):
  e,h,regen,cool=(.62,.68,1.8,1.8) if emphasis=='balanced' else (.38,.92,1.1,2.4) if emphasis=='heat' else (.92,.38,2.4,1.1)
  # Only one resistance type mitigates a particular hit. Summing all
  # three as simultaneous protection overvalues all-resist gear.
  profile=(.46,.30,.24) if emphasis=='balanced' else (.52,.36,.12) if emphasis=='heat' else (.52,.14,.34)
  defence=hp+ec*e+hc*h+er*regen+hr*cool+4.8*sum(a*b for a,b in zip(resist,profile))+block
  if t=='torso':u=defence-3.1*w
  elif t=='leg':
   # More HP and stomp are useful; a stationary leg is not universally best.
   mobility=(row['stepsPerWalk']*82+row['stepsPerJump']*72)*(1.12 if emphasis=='balanced' else .75)
   u=defence+.38*dmg+mobility+12*abs(row['push'])-3.3*w
  elif t=='module':
   # Modules compete for slots and the 1000kg build cap. Both single-role
   # specialists and combinations are valuable in a suitable build.
   synergy=.18*(min(max(ec,0),max(hc,0))+2*min(max(er,0),max(hr,0)))
   u=defence+synergy-3.0*w
  else:
   # Energy/heat drain and max-capacity/regeneration/cooling debuffs matter
   # alongside physical damage. Extremely costly one-off EMP/heat bombs can
   # still be effective in specialized builds; cost penalty is saturating.
   hweight=1.32 if emphasis=='heat' else .72; eweight=1.22 if emphasis=='energy' else .72
   disrupt=.65*max(0,hd-90) if emphasis=='heat' else .65*max(0,ed-90) if emphasis=='energy' else 0
   attack=dmg-.027*spread+hweight*hd+eweight*ed+.58*(hcap+ecap)+1.34*(hrec+erec)+2.55*sum(resist)+disrupt
   cost=.42*min(max(row['costHeat'],0),160)+.12*max(0,row['costHeat']-160)+.45*min(max(row['costEnergy'],0),160)+.14*max(0,row['costEnergy']-160)
   if emphasis=='heat':cost-=.10*min(max(row['costHeat'],0),160)
   if emphasis=='energy':cost-=.10*min(max(row['costEnergy'],0),160)
   support=(.30 if hp>=0 else .50)*hp+.22*(ec+hc)+.55*(er+hr)+block
   special=45 if t in ('teleport','charge','harpoon') else 0
   u=attack*repeat*availability+mov+support+special-cost*availability-1.45*w
  results.append(u)
 # Reward versatility without declaring a useful specialist weak solely for
 # its intended archetype. Weight- and role-relative ranks below normalize.
 return .60*statistics.mean(results)+.40*max(results)

def build_fit(row):
 """Complement the absolute-stat proxy with slot/weight/role efficiency.
 All values are dimensionless rankings within actual item classes. A shot's
 nominal damage alone misses cheap resistance drain and energy-free builds.
 This is a fixed, account-independent role proxy (not a dynamic drop rig).
 """
 t=row['type'];w=max(1,row['weight']);hp=row['HPBase']+row['HPAddon']
 e,h,g,c=(row[k] for k in ('energyBase','heatBase','energyAddon','heatAddon'))
 r=[max(0,row[k]) for k in ('resist1','resist2','resist3')]
 resist=sum(r);universal=min(r)
 # A slot occupied by a combined module supplies multiple needs. A universal
 # resistance module helps vs all three enemy elements across a team.
 if t=='module':
  core=e+h+2.2*(g+c)
  versatility=min(e,h)+1.8*min(g,c)+2.4*universal
  return (hp+core+2.6*max(r)+1.6*resist+versatility)/(w+16)
 if t=='torso':
  return (hp+.75*(e+h)+1.85*(g+c)+3.6*resist+2.8*universal)/(w+85)
 if t=='leg':
  movement=1.35*row['stepsPerWalk']+1.15*row['stepsPerJump']
  return (hp+95*movement+.28*max(0,row['damageBase']+.5*row['damageAddon'])+12*abs(row['push']))/(w+30)
 if t in ('charge','teleport','harpoon'):
  return (100+15*min(4,abs(row['push']))+max(0,row['damageBase']+.5*row['damageAddon'])+.65*(row['damageHeat']+row['damageEnergy']))/(w+12+row['costEnergy']*.20+row['costHeat']*.20)
 lo,hi=native_range(row);coverage=max(0,hi-lo+1)
 # Coverage and actual legal range: mid-range overlap, close- or long-range
 # specialties, and reposition opportunities. Limited-use support weapons
 # still retain high value when their one-time benefit is unusually large.
 hit=max(0,row['damageBase']+.5*row['damageAddon'])
 drain=max(0,row['damageEnergy'])+max(0,row['damageHeat'])
 capacity=max(0,row['damageEnergyBase'])+max(0,row['damageHeatBase'])
 regen=max(0,row['damageEnergyAddon'])+max(0,row['damageHeatAddon'])
 debuff=3.0*resist+.70*capacity+1.7*regen
 mobility=12*min(4,abs(row['push']))+8*min(4,abs(row['pushSelf']))
 uses=row['uses'];repeat=1 if uses==0 else .78+.22*min(uses,5)/5
 availability=.62+.38*min(1,coverage/4)
 # No-energy attacks preserve a usable action during shutdown; the same
 # applies to heat-free attacks in specialized energy builds. Backfire is
 # accounted at full weight here rather than ignored for raw DPS.
 free=18*(row['costEnergy']==0)+12*(row['costHeat']==0)
 backfire=max(0,-hp)
 return (availability*repeat*(hit+.85*drain+debuff)+mobility+free-.40*backfire)/(w+22+.18*max(0,row['costEnergy'])+.18*max(0,row['costHeat']))


def percentile(data,value):
 return (sum(x<value for x in data)+.5*sum(x==value for x in data))/len(data)

def native_upgrade_cost(start, byid):
 """Minimum gold and boost power from fresh card to its reachable endpoint.

 BMUpgradeManager.getUpgradeData charges per-level upgradeGoldCost (full
 cost when an entire level delta is funded), carries next.minPowerToHave
 within a tier, resets power at evolution/ascension and charges that edge's
 fee. Only actual positive upgradeToItemID edges count: a terminal row may
 retain a nonzero evolutionGoldCost without an available transform. Gold is
 a lower bound (batch rounding, materials/relics not priced here). Actual
 boost fodder count depends on element/subtype bonuses and the player's
 inventory, and is intentionally not fabricated.
 """
 r=start;seen=set();power=boost_gold=transform_gold=ascend_gold=0
 boost_steps=transforms=ascensions=0
 assert r['displayLevel']==1 and r['minPowerToHave']==0
 while r['upgradeToItemID']>0:
  assert r['itemID'] not in seen;seen.add(r['itemID'])
  nxt=byid[r['upgradeToItemID']];assert nxt['chainID']==start['chainID']
  if r['upgradeGoldCost']>0:
   assert nxt['specialStatus']==r['specialStatus'] and nxt['displayLevel']==r['displayLevel']+1
   delta=r['powerToUpgrade']-r['minPowerToHave']
   assert delta>0 and nxt['minPowerToHave']==r['powerToUpgrade']
   assert r['evolutionGoldCost']<=0 and r['ascensionGoldCost']<=0
   power+=delta;boost_gold+=r['upgradeGoldCost'];boost_steps+=1
  else:
   assert nxt['specialStatus']>r['specialStatus'] and nxt['displayLevel']==1 and nxt['minPowerToHave']==0
   # Native canEvolve and canAscend are mutually exclusive on an actual edge.
   if r['ascensionGoldCost']>0:
    assert r['evolutionGoldCost']<=0;ascend_gold+=r['ascensionGoldCost'];ascensions+=1
   else:
    assert r['evolutionGoldCost']>0;transform_gold+=r['evolutionGoldCost'];transforms+=1
  r=nxt
 return dict(upgrade_power=power,upgrade_gold=boost_gold+transform_gold+ascend_gold,
             boost_gold=boost_gold,transform_gold=transform_gold,ascend_gold=ascend_gold,
             boost_steps=boost_steps,transforms=transforms,ascensions=ascensions,
             endpoint_id=r['itemID'])

def build_model(records=None):
 rows=records if records is not None else catalog()[0];byid={r['itemID']:r for r in rows};free,premium,factory=drop_pools(rows)
 chains=defaultdict(list)
 for r in rows:
  if r['type'] in EQUIPMENT:chains[r['chainID']].append(r)
 eligible=[byid[i] for i in sorted(set(free+premium))];metrics={};groups=defaultdict(list);broad=defaultdict(list)
 names={r['fullName'] for r in eligible}
 assert (set(META_END)|set(EARLY_STAPLES)|set(META_SOFT_CAP)) <= names, 'unknown meta anchor: '+str((set(META_END)|set(EARLY_STAPLES)|set(META_SOFT_CAP))-names)
 for x in eligible:
  chain=chains[x['chainID']];tier=x['specialStatus'];start=min(r['specialStatus'] for r in chain);end=max(r['specialStatus'] for r in chain)
  tiermax=max((r for r in chain if r['specialStatus']==tier),key=lambda r:r['displayLevel']);endmax=max(chain,key=lambda r:(r['specialStatus'],r['displayLevel']))
  effort=native_upgrade_cost(x,byid)
  assert effort['endpoint_id']==endmax['itemID']
  upgrade_effort=math.log1p(effort['upgrade_power']+effort['upgrade_gold']*.25)
  m={'id':x['itemID'],'name':x['fullName'],'chain':x['chainID'],'tier':tier,'category':category(x),'role':role(x),'natural':start,'end':end,'premium_L_D':bool(start==3 and end>=4),'start_utility':utility(x),'tier_utility':utility(tiermax),'end_utility':utility(endmax),'start_fit':build_fit(x),'tier_fit':build_fit(tiermax),'end_fit':build_fit(endmax),'upgrade_effort':upgrade_effort,'weight':x['weight'],**effort}
  metrics[x['itemID']]=m;groups[(tier,role(x))].append(m);broad[(tier,category(x))].append(m)
 for m in metrics.values():
  a=groups[(m['tier'],m['role'])];b=broad[(m['tier'],m['category'])]
  def rank(key):
   broad_rank=percentile([z[key] for z in b],m[key]);role_rank=percentile([z[key] for z in a],m[key]);mix=min(.80,max(0,(len(a)-1)/5));return mix*role_rank+(1-mix)*broad_rank
  early=.35*rank('start_utility')+.35*rank('tier_utility')+.15*rank('start_fit')+.15*rank('tier_fit')
  late=.58*rank('end_utility')+.42*rank('end_fit');cost=rank('upgrade_effort')
  raw_late=late
  # Early anchors are bounded boosts; endgame staples use an explicit
  # documented demand floor rather than trusting isolated stat scores.
  if m['name'] in EARLY_STAPLES:early+=min(.18,.65*max(0,EARLY_STAPLES[m['name']]-early))
  if m['name'] in META_END:late=max(late,META_END[m['name']])
  if m['name'] in META_SOFT_CAP:late-=.50*max(0,late-META_SOFT_CAP[m['name']])
  # Legendary food with no Mythical path receives a small endpoint penalty.
  # Early useful C/R/E equipment stays accessible even with a strong endgame.
  late_share=(.25,.33,.47,.65)[m['tier']];s=(1-late_share)*early+late_share*late-.06*(cost-.5)
  if m['end']<4:s-=.075
  # Strongly evidenced endgame staples have a conservative demand floor at
  # Legendary, because drop desirability includes real build demand, not
  # raw isolated stats alone (e.g. HP plate, dual-core modules and fortresses).
  if m['tier']==3 and m['name'] in META_END:s=max(s,META_END[m['name']]-.045)
  m['score']=clamp(s,0,1);m['early_percentile']=early;m['late_percentile']=late;m['raw_late_percentile']=raw_late;m['meta_anchor']=META_END.get(m['name']);m['late_role_fit_percentile']=rank('end_fit')
  m['strength_band']='S' if m['score']>=.83 else 'A' if m['score']>=.66 else 'B' if m['score']>=.40 else 'C' if m['score']>=.20 else 'D'
 return metrics,free,premium,factory

def normalize(values):
 total=sum(values.values());assert total>0;return {k:v/total for k,v in values.items()}

def bounded_scale(values,total,lo=0.,hi=1.):
 """Closest multiplicative projection to a sum with per-item bounds."""
 assert total>=len(values)*lo-1e-9 and total<=len(values)*hi+1e-9
 l,h=0.,1.
 def calc(x):return {i:max(lo,min(hi,p*x)) for i,p in values.items()}
 while sum(calc(h).values())<total-1e-12:h*=2
 for _ in range(60):
  mid=(l+h)/2
  if sum(calc(mid).values())<total:l=mid
  else:h=mid
 r=calc((l+h)/2)
 assert abs(sum(r.values())-total)<1e-8
 return r

def strict_legendary_projection(q,metrics):
 """Strict user-requested rarity hierarchy without discarding meta value.
 Keep measured 44% transforming natural L / all Legendary mass exactly.
 Two terminal natural-L items formerly received outsized probability; their
 separate share was not measured. Move only its excess into natural Epic
 starters. C/R-start masses stay unchanged. Choose the feasible cutoff with
 minimum probability distortion and mild per-category shift penalty.
 The 0.94 internal cap leaves rounding headroom for the public 0.95 rule.
 """
 P={i:p for i,p in q.items() if metrics[i]['premium_L_D']}
 terminal={i:p for i,p in q.items() if metrics[i]['natural']==3 and not metrics[i]['premium_L_D']}
 E={i:p for i,p in q.items() if metrics[i]['natural']==2}
 O={i:p for i,p in q.items() if metrics[i]['natural']<2}
 assert P and terminal and E and O and abs(sum(P.values())-CONFIG['premium_L_D_fraction'])<1e-7
 cap_factor=CONFIG['strict_legendary_cap_factor']
 lo=sum(P.values())/(len(P)*cap_factor)+1e-6
 base_mass={cat:sum(p for i,p in q.items() if metrics[i]['category']==cat) for cat in CATEGORY_PRIOR}
 best=None
 for j in range(121):
  tau=lo+j*.00002;cap=cap_factor*tau
  ts=min(sum(terminal.values()),len(terminal)*cap)
  es=sum(E.values())+sum(terminal.values())-ts
  if es<len(E)*tau:continue
  pp=bounded_scale(P,sum(P.values()),hi=cap)
  tt=bounded_scale(terminal,ts,hi=cap)
  ee=bounded_scale(E,es,lo=tau)
  r={**O,**pp,**tt,**ee}
  assert abs(sum(r.values())-1)<1e-8
  kl=sum(p*math.log(p/q[i]) for i,p in r.items())
  mass={cat:sum(p for i,p in r.items() if metrics[i]['category']==cat) for cat in CATEGORY_PRIOR}
  obj=kl+2*sum((base_mass[k]-mass[k])**2 for k in mass)
  if best is None or obj<best[0]:best=(obj,r)
 assert best is not None
 v=best[1]
 # Quantize per group to retain the observed transformable share to the
 # exact millionth. Any rounding remainder is assigned to E-start group.
 masses=[round(CONFIG['premium_L_D_fraction']*CDF_SCALE),round(sum(v[i] for i in terminal)*CDF_SCALE),round(sum(v[i] for i in O)*CDF_SCALE)]
 masses.append(CDF_SCALE-sum(masses));qnew={}
 for group,mass in zip((P,terminal,O,E),masses):
  cond=normalize({i:v[i] for i in group})
  qnew.update({i:p/CDF_SCALE for i,p in quantize_mass(cond,mass).items()})
 assert max(p for i,p in qnew.items() if metrics[i]['natural']==3)<=CONFIG['strict_legendary_ratio_limit']*min(p for i,p in qnew.items() if metrics[i]['natural']==2)
 assert abs(sum(p for i,p in qnew.items() if metrics[i]['premium_L_D'])-CONFIG['premium_L_D_fraction'])<1e-10
 return qnew

def within_pool(ids,metrics,tier,pressure_scale=1.0,calibrate_premium=True,prefer_natural_epic=False):
 ids=list(ids);assert ids and all(metrics[i]['tier']==tier for i in ids)
 groups=defaultdict(list)
 for i in ids:groups[metrics[i]['category']].append(i)
 # Soft category prior keeps smaller body/special pools more accessible
 # without the handful of utility items dominating. Count blend limits it.
 prior_total=sum(CATEGORY_PRIOR[c] for c in groups)
 masses={c:CONFIG['category_count_blend']*len(a)/len(ids)+(1-CONFIG['category_count_blend'])*CATEGORY_PRIOR[c]/prior_total for c,a in groups.items()}
 pressure=TIER_PRESSURE[tier]*pressure_scale
 weights={}
 for i in ids:
  x=metrics[i]
  weight=math.exp(pressure*(.50-x['score']))
  # In an already-transformed Legendary card pool, a natural Epic is more
  # obtainable than a natural Legendary with comparable utility. Maintain
  # the aggregate premium fraction separately from this per-card factor.
  if tier==3:weight*=({0:1.10,1:1.08,2:1.16,3:.92}[x['natural']])
  # Do not suppress accessible early build staples because their max rarity
  # happens to be competitive. Bounded early progression boost, no pity.
  if tier<=1 and x['name'] in EARLY_STAPLES:weight*=1.08
  weights[i]=clamp(weight,CONFIG['min_weight'],CONFIG['max_weight'])
 def category_fit():
  for c,a in groups.items():
   total=sum(weights[i] for i in a)
   for i in a:weights[i]*=masses[c]/total
 category_fit()
 premium={i for i in ids if metrics[i]['premium_L_D']}
 def fit_group(group,goal):
  assert group and group!=set(ids) and 0<goal<1
  for _ in range(160):
   a=sum(weights[i] for i in group);b=sum(weights[i] for i in ids if i not in group)
   for i in ids:weights[i]*=goal/a if i in group else (1-goal)/b
   category_fit()
   if abs(sum(weights[i] for i in group)-goal)<1e-10:break
  assert abs(sum(weights[i] for i in group)-goal)<1e-7
 # 65/148 premium-natural transforming Legendary cards observed; 44% of
 # all Legendary cards. Fits the broad evidence, not an item frequency claim.
 if tier==3 and calibrate_premium and premium and premium!=set(ids) and len(ids)>=200:
  fit_group(premium,CONFIG['premium_L_D_fraction'])
  weights=strict_legendary_projection(normalize(weights),metrics)
 # Factory level 20 reports favor natural E→M gear in the Epic portion.
 # The strength of that preference is a local design estimate, not known.
 if tier==2 and prefer_natural_epic:
  natural={i for i in ids if metrics[i]['natural']==2 and metrics[i]['end']>=4}
  fit_group(natural,CONFIG['factory20_natural_epic_transformable_fraction'])
 assert abs(sum(weights.values())-1)<1e-8 and all(v>0 for v in weights.values())
 return normalize(weights)

# Local design, never claim these are original server rates. Exact eligible
# pools are unchanged; guaranteed single-tier recipes remain guaranteed.
# #20 is anchored to community 20% estimates (2022 and 2026); #2/#10 are
# conservative progression tradeoffs vs guaranteed recipes, not measurements.
# #14 reports a rare chance; #15 reports Common/Rare kits only. These
# recipe memberships are evidence-based local corrections; exact fractions
# remain estimates. Earned Epic/Legendary kits elsewhere are untouched.
FACTORY_MIXED_MASS={2:(800000,200000,0,0),10:(0,850000,150000,0),
                    14:(900000,100000,0,0),15:(800000,200000,0,0),20:(0,0,800000,200000)}
CONFIG['factory_candidate_mixed_mass_ppm']=FACTORY_MIXED_MASS

def factory_masses(recipe,ids,tiers):
 present={tiers[i] for i in ids}
 if recipe in FACTORY_MIXED_MASS:mass=FACTORY_MIXED_MASS[recipe]
 else:
  assert len(present)==1
  mass=tuple(CDF_SCALE if t in present else 0 for t in range(4))
 assert sum(mass)==CDF_SCALE and present=={t for t,v in enumerate(mass) if v}
 return mass

def contexts(metrics,free,premium,factory):
 # (name, rarity fractions, count mixture, allowed IDs, weight pressure)
 allids=sorted(metrics);pools={t:[i for i in allids if metrics[i]['tier']==t] for t in range(4)}
 from pathlib import Path
 old=json.loads(Path('data/offline_drop_weights.json').read_text());arena=json.loads(Path('data/local_arena_economy.json').read_text());season=json.loads(Path('data/local_arena_season_rewards.json').read_text())
 def make(name,rarities,count,ids=allids,pressure=1.):return (name,rarities,count,ids,pressure)
 fp=[(1-FREE_EPIC_SHARE)*len(pools[0])/len(free),(1-FREE_EPIC_SHARE)*len(pools[1])/len(free),FREE_EPIC_SHARE,0];box=[0,0,1-old['premium_box_legendary'],old['premium_box_legendary']];pack=[0,0,1-old['premium_pack_legendary'],old['premium_pack_legendary']];mix=[.725,.26,.015,0];fortune=[.053,.63,.28,.037]
 yield make('timed_free',fp,[(1,1)],free+pools[2],.85)
 yield make('premium_box',box,[(1,1)],premium)
 yield make('premium_pack',pack,[(5,1)],premium)
 yield make('daily_login_free_box',fp,[(1,1)],free+pools[2],.85)
 yield make('daily_login_premium_box',box,[(1,1)],premium)
 yield make('level_epic_card',[0,0,1,0],[(1,1)],premium)
 yield make('level_premium_card',box,[(1,1)],premium)
 yield make('campaign_mix',mix,[(2,.5),(3,.5)],pressure=.85)
 yield make('legacy_unclaimed_mix',mix,[(3,1)],pressure=.85)
 yield make('campaign_fortune',fortune,[(2,1)],pressure=.92)
 yield make('timed_fortune',fortune,[(2,1)],pressure=.92)
 yield make('campaign_first_boss_random_card',fortune,[(1,1)],pressure=.92) # one fixed Power Unit separately
 yield make('chapter_premium_pack',pack,[(5,1)],premium)
 yield make('chapter_premium_box_vandal',box,[(1,1)],premium)
 yield make('chapter6_legendary', [0,0,0,1],[(1,1)],premium,.85)
 yield make('chapter7_legendary', [0,0,0,1],[(2,1)],premium,.85)
 ar=[x/100 for x in arena['mix_rarity_weights']]
 for n in sorted(set(arena['mix_cards_by_rank'])-{0}):yield make(f'arena_daily_mix_{n}_cards',ar,[(n,1)],pressure=.90) # shares native seasonPick tier dispatcher
 for tier,boxid,weights,relic,relicweights in season['tiers']:
  yield make(f'arena_season_rank_{tier}_id{boxid}',[x/100 for x in weights],[(3,1)],pressure=.90)
 # Eligible IDs unchanged; exact intended CDF shares. Factory 15 is a
 # separate non-equipment export because it has no build-strength score.
 rarity={i:m['tier'] for i,m in metrics.items()}
 for n in range(1,21):
  if n==15:continue
  pool=factory[n];ratio=[v/CDF_SCALE for v in factory_masses(n,pool,rarity)]
  yield make(f'factory_{n}_review',ratio,[(1,1)],pool,.8)

CDF_SCALE=1_000_000

def quantize(probs):
 """Integer largest-remainder mass, no zero-probability legal item."""
 raw={i:p*CDF_SCALE for i,p in probs.items()};counts={i:max(1,int(v)) for i,v in raw.items()}
 remain=CDF_SCALE-sum(counts.values());assert remain>=0
 for i in sorted(raw,key=lambda x:(-(raw[x]-int(raw[x])),x))[:remain]:counts[i]+=1
 assert sum(counts.values())==CDF_SCALE and min(counts.values())>0
 return counts

def quantize_mass(probs,mass):
 """Largest-remainder allocation to an exact integer tier mass."""
 assert int(mass)==mass and mass>=len(probs) and abs(sum(probs.values())-1)<1e-8
 raw={i:p*mass for i,p in probs.items()}
 counts={i:max(1,int(v))for i,v in raw.items()}
 remain=mass-sum(counts.values());assert remain>=0
 for i in sorted(raw,key=lambda x:(-(raw[x]-int(raw[x])),x))[:remain]:counts[i]+=1
 assert sum(counts.values())==mass and min(counts.values())>0
 return counts

def cdf(probs):
 counts=quantize(probs);total=0;out=[]
 for i,v in sorted(counts.items()):total+=v;out.extend((i,total))
 assert total==CDF_SCALE;return out

def runtime_tables(records=None):
 """Tables consumed by the native item picker. No rarity/eligibility change."""
 metrics,free,premium,_=build_model(records);pool={t:[i for i in sorted(metrics) if metrics[i]['tier']==t] for t in range(4)};out={}
 for name,tiers,pressure in [('free',range(3),.85),('premium',(2,3),1.),('mix',range(3),.85),('fortune',range(4),.92),('season',range(4),.90),('chapter',(3,),.85)]:
  for t in tiers:out[f'{name}{t}']=cdf(within_pool(pool[t],metrics,t,pressure_scale=pressure))
 return out

def distribute(context,metrics):
 name,tiers,counts,ids,pressure=context;assert abs(sum(tiers)-1)<1e-8
 probs={};cond={}
 for t,share in enumerate(tiers):
  if share<=0:continue
  pool=[i for i in ids if metrics[i]['tier']==t];p=within_pool(pool,metrics,t,pressure_scale=pressure,prefer_natural_epic=name=='factory_20_review')
  if name.startswith('factory_'):
   mass=round(share*CDF_SCALE)
   if t==3 and len(pool)>=200:
    # Preserve the calibrated exact L→M/D share even in the recipe's
    # reduced 200,000-unit Legendary mass. Quantizing the entire pool in
    # one step can drift several units across the subgroup boundary.
    groups=[{i:v for i,v in p.items() if metrics[i]['premium_L_D']},
            {i:v for i,v in p.items() if metrics[i]['natural']==3 and not metrics[i]['premium_L_D']},
            {i:v for i,v in p.items() if metrics[i]['natural']<2},
            {i:v for i,v in p.items() if metrics[i]['natural']==2}]
    masses=[round(mass*CONFIG['premium_L_D_fraction']),round(mass*sum(groups[1].values())),round(mass*sum(groups[2].values()))]
    masses.append(mass-sum(masses));counts={}
    for group,submass in zip(groups,masses):counts.update(quantize_mass(normalize(group),submass))
    assert max(counts[i] for i in pool if metrics[i]['natural']==3)<=CONFIG['strict_legendary_ratio_limit']*min(counts[i] for i in pool if metrics[i]['natural']==2)
   else:counts=quantize_mass(p,mass)
   for i,v in counts.items():
    probs[i]=v/CDF_SCALE;cond[i]=v/mass
   continue
  p={i:v/CDF_SCALE for i,v in quantize(p).items()}
  if name=='chapter_premium_box_vandal' and t==2:
   assert CONFIG['special_id6_epic_item'] in p;s=CONFIG['special_id6_epic_share'];p={i:v*(1-s)+(s if i==CONFIG['special_id6_epic_item'] else 0) for i,v in p.items()}
  for i,v in p.items():probs[i]=share*v;cond[i]=v
 assert abs(sum(probs.values())-1)<1e-8
 return probs,cond

def factory_probability_tables(records=None):
 """Current legal recipe pools; equipment score and explicit rarity ppm."""
 rows=records if records is not None else catalog()[0]
 byid={r['itemID']:r for r in rows}
 metrics,free,premium,factory=build_model(rows);out={}
 for ctx in contexts(metrics,free,premium,factory):
  if not ctx[0].startswith('factory_'):continue
  n=int(ctx[0].split('_')[1]);out[n]=distribute(ctx,metrics)[0]
 # Kits are consumable boost materials, not equipment. One per allowed tier.
 ids=factory[15];tiers={i:byid[i]['specialStatus']for i in ids}
 assert len(ids)==len(set(tiers.values()))==2
 mass=factory_masses(15,ids,tiers)
 out[15]={i:mass[t]/CDF_SCALE for i,t in tiers.items()}
 assert set(out)==set(range(1,21))
 for n,p in out.items():
  assert p.keys()==set(factory[n]) and all(v>0 for v in p.values()) and abs(sum(p.values())-1)<1e-9
 return out

def factory_runtime_tables(records=None):
 result={}
 for n,probs in factory_probability_tables(records).items():
  acc=0;flat=[]
  for i,v in sorted(probs.items()):
   count=round(v*CDF_SCALE);assert count>0
   acc+=count;flat.extend((i,acc))
  assert acc==CDF_SCALE
  result[str(n)]=flat
 return result

def generate(outdir='data'):
 metrics,free,premium,factory=build_model();out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
 fields=['id','name','chain','tier','category','role','natural','end','premium_L_D','weight','endpoint_id','start_utility','tier_utility','end_utility','start_fit','tier_fit','end_fit','early_percentile','late_percentile','raw_late_percentile','late_role_fit_percentile','meta_anchor','upgrade_power','upgrade_gold','boost_gold','transform_gold','ascend_gold','boost_steps','transforms','ascensions','score','strength_band']
 with (out/'loot_item_strength_review.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
  for i in sorted(metrics):w.writerow({k:(round(v,6) if isinstance(v,float) else v) for k,v in metrics[i].items()})
 summary={};tables={}
 with (out/'loot_item_chances_review.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['box_context','item_id','item_name','tier','category','strength_score','strength_band','share_given_rarity_pct','chance_per_card_pct','chance_at_least_once_per_box_pct','mean_cards_per_box','basis'])
  for ctx in contexts(metrics,free,premium,factory):
   name,tiers,counts,ids,pressure=ctx;probs,cond=distribute(ctx,metrics);tables[name]=probs
   for i,p in sorted(probs.items()):
    m=metrics[i];atleast=sum(cw*(1-(1-p)**n) for n,cw in counts)
    w.writerow([name,i,m['name'],TIER_NAMES[m['tier']],m['category'],f"{m['score']:.6f}",m['strength_band'],f'{cond[i]*100:.8f}',f'{p*100:.8f}',f'{atleast*100:.8f}',sum(n*cw for n,cw in counts),'local evidence-calibrated estimate, not original item odds'])
   summary[name]={'eligible':len(probs),'mass_by_rarity':{TIER_NAMES[t]:sum(p for i,p in probs.items() if metrics[i]['tier']==t) for t in range(4)},'premium_L_D_per_card':sum(p for i,p in probs.items() if metrics[i]['premium_L_D']),
       'legendary_mass_by_start':{TIER_NAMES[t]:sum(p for i,p in probs.items() if metrics[i]['tier']==3 and metrics[i]['natural']==t) for t in range(4)},
       'legendary_mean_per_item_by_start':{TIER_NAMES[t]:statistics.mean([p for i,p in probs.items() if metrics[i]['tier']==3 and metrics[i]['natural']==t] or [0]) for t in range(4)},
       'chance_any_legendary_per_box':sum(cw*(1-(1-sum(p for i,p in probs.items() if metrics[i]['tier']==3))**n) for n,cw in counts),
       'chance_any_premium_per_box':sum(cw*(1-(1-sum(p for i,p in probs.items() if metrics[i]['premium_L_D']))**n) for n,cw in counts),
       'strict_max_L_start_vs_min_E_start':(max((p for i,p in probs.items() if metrics[i]['tier']==3 and metrics[i]['natural']==3),default=0)/min((p for i,p in probs.items() if metrics[i]['tier']==3 and metrics[i]['natural']==2),default=1)),'category_mass':{c:sum(p for i,p in probs.items() if metrics[i]['category']==c) for c in CATEGORY_PRIOR},'mean_cards':sum(n*cw for n,cw in counts),'min_card_chance':min(probs.values()),'max_card_chance':max(probs.values())}
  
 # Large seeded Monte Carlo sanity, keeping error tolerances statistical.
 rng=random.Random(67);checks={}
 for name in ('premium_pack','campaign_mix','campaign_fortune','chapter7_legendary','factory_20_review'):
  probs=tables[name];ids=list(probs);draws=rng.choices(ids,weights=list(probs.values()),k=100000);counts=Counter(metrics[i]['tier'] for i in draws);premium_count=sum(metrics[i]['premium_L_D'] for i in draws)
  expected=summary[name]['mass_by_rarity'];assert all(abs(counts[t]/len(draws)-expected[TIER_NAMES[t]])<.007 for t in range(4));assert abs(premium_count/len(draws)-summary[name]['premium_L_D_per_card'])<.007
  checks[name]={'draws':len(draws),'rarity_counts':{TIER_NAMES[t]:counts[t] for t in range(4)},'premium_L_D':premium_count}
 kit_rows=factory_probability_tables()[15]
 report={'config':CONFIG,'factory15_power_kit_probabilities':kit_rows,'item_rows':len(metrics),'contexts':summary,'seeded_checks':checks,'meta_end_anchors':META_END,'early_staple_anchors':EARLY_STAPLES,'meta_soft_caps':META_SOFT_CAP,'fixed_level_milestones':{'200':11841,'250':13301},'sources':['https://www.reddit.com/r/SuperMechs/comments/1ibc0x2/premium_packs_research/','https://www.reddit.com/r/SuperMechs/comments/1jyqcda','https://community.supermechs.com/topic/10441-an-in-depth-introduction-to-supermechs/']+META_SOURCES,'note':'Role/category strength model; aggregate observations, not original server item-level odds. Strict local rule: all natural L-start Legendary odds ≤95% of the least likely natural E-start Legendary in the same source; 44% transformable L-start conditional mass retained. Runtime uses integer CDF units (1,000,000 conditional per tier); factory tables compiled from exact integer masses; early and premium level cards follow their existing native picker.'}
 (out/'loot_balance_summary_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(f'{len(metrics)} eligible item-tier starts; {len(summary)} contexts; {sum(s["eligible"] for s in summary.values())} nonzero chances; seeded checks PASS')
 return metrics,tables,report

if __name__=='__main__':generate()
