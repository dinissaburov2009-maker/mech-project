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
TIER_PRESSURE=(.22,.34,.52,.76)
CONFIG={'version':5,'category_count_blend':.60,'premium_L_D_fraction':.44,
        'pressure':TIER_PRESSURE,'min_weight':.58,'max_weight':1.48,
        'special_id6_epic_item':25656,'special_id6_epic_share':.03}
# Public build guidance (2024–2026): bounded corrections for well-established
# staple roles, not original item odds. The ordinary statistical score still
# applies to every item; meta anchors are explicit and reviewable.
META_END={'Platinum Plating':.82,'Overload Preventor':.87,'Quad Core Booster':.88,'Combined Engine Unit':.73,'Platinum Fortress':.83,'Plasma Fortress':.83,'Energy Fortress':.83,'Molten Platinum Vest':.85,'Lightning Platinum Vest':.85,'Nightmare':.76,'Swoop':.77,'Bunker Shell':.75}
EARLY_STAPLES={'Frantic Brute':.72,'Malice Beam':.70,'Corrupt Light':.70,'Rock Recoiler':.74,'Nightfall':.70,'Desolation':.68,'DawnBlaze':.68,'Massive Lava Feet':.70,'Massive Stone Feet':.70,'Massive Shocker Feet':.70,'Windigo':.72}
META_SOURCES=['https://www.reddit.com/r/SuperMechs/comments/1ic4noy','https://www.reddit.com/r/SuperMechs/comments/1lizu7z','https://www.reddit.com/r/SuperMechs/comments/1brwajy','https://community.supermechs.com/topic/11059-torsos/','https://community.supermechs.com/topic/5932-special-offers/']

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
 assert set(META_END)|set(EARLY_STAPLES) <= names, 'unknown meta anchor: '+str((set(META_END)|set(EARLY_STAPLES))-names)
 for x in eligible:
  chain=chains[x['chainID']];tier=x['specialStatus'];start=min(r['specialStatus'] for r in chain);end=max(r['specialStatus'] for r in chain)
  tiermax=max((r for r in chain if r['specialStatus']==tier),key=lambda r:r['displayLevel']);endmax=max(chain,key=lambda r:(r['specialStatus'],r['displayLevel']))
  effort=native_upgrade_cost(x,byid)
  assert effort['endpoint_id']==endmax['itemID']
  upgrade_effort=math.log1p(effort['upgrade_power']+effort['upgrade_gold']*.25)
  m={'id':x['itemID'],'name':x['fullName'],'chain':x['chainID'],'tier':tier,'category':category(x),'role':role(x),'natural':start,'end':end,'premium_L_D':bool(start==3 and end>=4),'start_utility':utility(x),'tier_utility':utility(tiermax),'end_utility':utility(endmax),'upgrade_effort':upgrade_effort,'weight':x['weight'],**effort}
  metrics[x['itemID']]=m;groups[(tier,role(x))].append(m);broad[(tier,category(x))].append(m)
 for m in metrics.values():
  a=groups[(m['tier'],m['role'])];b=broad[(m['tier'],m['category'])]
  def rank(key):
   broad_rank=percentile([z[key] for z in b],m[key]);role_rank=percentile([z[key] for z in a],m[key]);mix=min(.80,max(0,(len(a)-1)/5));return mix*role_rank+(1-mix)*broad_rank
  early=.50*rank('start_utility')+.50*rank('tier_utility');late=rank('end_utility');cost=rank('upgrade_effort')
  # Early anchors are bounded boosts; endgame staples use an explicit
  # documented demand floor rather than trusting isolated stat scores.
  if m['name'] in EARLY_STAPLES:early+=min(.18,.65*max(0,EARLY_STAPLES[m['name']]-early))
  if m['name'] in META_END:late=max(late,META_END[m['name']])
  # Legendary food with no Mythical path receives a small endpoint penalty.
  # Early useful C/R/E equipment stays accessible even with a strong endgame.
  late_share=(.27,.33,.42,.55)[m['tier']];s=(1-late_share)*early+late_share*late-.045*(cost-.5)
  if m['end']<4:s-=.075
  # Strongly evidenced endgame staples have a conservative demand floor at
  # Legendary, because drop desirability includes real build demand, not
  # raw isolated stats alone (e.g. HP plate, dual-core modules and fortresses).
  if m['tier']==3 and m['name'] in META_END:s=max(s,META_END[m['name']]-.07)
  m['score']=clamp(s,0,1);m['early_percentile']=early;m['late_percentile']=late
  m['strength_band']='S' if m['score']>=.83 else 'A' if m['score']>=.66 else 'B' if m['score']>=.40 else 'C' if m['score']>=.20 else 'D'
 return metrics,free,premium,factory

def normalize(values):
 total=sum(values.values());assert total>0;return {k:v/total for k,v in values.items()}

def within_pool(ids,metrics,tier,pressure_scale=1.0,calibrate_premium=True):
 ids=list(ids);assert ids and all(metrics[i]['tier']==tier for i in ids)
 groups=defaultdict(list)
 for i in ids:groups[metrics[i]['category']].append(i)
 # Soft category prior keeps smaller body/special pools more accessible
 # without the handful of utility items dominating. Count blend limits it.
 prior_total=sum(CATEGORY_PRIOR[c] for c in groups)
 masses={c:CONFIG['category_count_blend']*len(a)/len(ids)+(1-CONFIG['category_count_blend'])*CATEGORY_PRIOR[c]/prior_total for c,a in groups.items()}
 pressure=TIER_PRESSURE[tier]*pressure_scale
 weights={i:clamp(math.exp(pressure*(.50-metrics[i]['score'])),CONFIG['min_weight'],CONFIG['max_weight']) for i in ids}
 def category_fit():
  for c,a in groups.items():
   total=sum(weights[i] for i in a)
   for i in a:weights[i]*=masses[c]/total
 category_fit()
 premium={i for i in ids if metrics[i]['premium_L_D']}
 # Fit empirical ~44% L-start transformable among Legendary draws. Only
 # if both groups exist AND this is the full rarity pool. Special recipes
 # restricted to a type never receive an impossible forced ratio.
 if tier==3 and calibrate_premium and premium and premium!=set(ids) and len(ids)>=200:
  goal=CONFIG['premium_L_D_fraction']
  for _ in range(120):
   a=sum(weights[i] for i in premium);b=sum(weights[i] for i in ids if i not in premium)
   for i in ids:weights[i]*=goal/a if i in premium else (1-goal)/b
   category_fit()
   if abs(sum(weights[i] for i in premium)-goal)<1e-10:break
  assert abs(sum(weights[i] for i in premium)-goal)<1e-7
 assert abs(sum(weights.values())-1)<1e-8 and all(v>0 for v in weights.values())
 return normalize(weights)

# Local design, never claim these are original server rates. Exact eligible
# pools are unchanged; guaranteed single-tier recipes remain guaranteed.
# #20 is anchored to community 20% estimates (2022 and 2026); #2/#10 are
# conservative progression tradeoffs vs guaranteed recipes, not measurements.
# #15 retains all currently eligible kit IDs, but rare E/L tails address
# uncertain original reports of only Common/Rare. Explicitly provisional.
FACTORY_MIXED_MASS={2:(800000,200000,0,0),10:(0,850000,150000,0),
                    15:(795000,200000,4000,1000),20:(0,0,800000,200000)}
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
 fp=[len(pools[0])/len(free),len(pools[1])/len(free),0,0];box=[0,0,1-old['premium_box_legendary'],old['premium_box_legendary']];pack=[0,0,1-old['premium_pack_legendary'],old['premium_pack_legendary']];mix=[.725,.26,.015,0];fortune=[.053,.63,.28,.037]
 yield make('timed_free',fp,[(1,1)],free,.85)
 yield make('premium_box',box,[(1,1)],premium)
 yield make('premium_pack',pack,[(5,1)],premium)
 yield make('daily_login_free_box',fp,[(1,1)],free,.85)
 yield make('daily_login_premium_box',box,[(1,1)],premium)
 yield make('campaign_mix',mix,[(2,.5),(3,.5)],pressure=.85)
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
 for name,tiers,pressure in [('free',range(2),.85),('premium',(2,3),1.),('mix',range(3),.85),('fortune',range(4),.92),('season',range(4),.90),('chapter',(3,),.85)]:
  for t in tiers:out[f'{name}{t}']=cdf(within_pool(pool[t],metrics,t,pressure_scale=pressure))
 return out

def distribute(context,metrics):
 name,tiers,counts,ids,pressure=context;assert abs(sum(tiers)-1)<1e-8
 probs={};cond={}
 for t,share in enumerate(tiers):
  if share<=0:continue
  pool=[i for i in ids if metrics[i]['tier']==t];p=within_pool(pool,metrics,t,pressure_scale=pressure)
  if name.startswith('factory_'):
   mass=round(share*CDF_SCALE)
   for i,v in quantize_mass(p,mass).items():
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
 assert len(ids)==len(set(tiers.values()))==4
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
 fields=['id','name','chain','tier','category','role','natural','end','premium_L_D','weight','endpoint_id','start_utility','tier_utility','end_utility','early_percentile','late_percentile','upgrade_power','upgrade_gold','boost_gold','transform_gold','ascend_gold','boost_steps','transforms','ascensions','score','strength_band']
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
   summary[name]={'eligible':len(probs),'mass_by_rarity':{TIER_NAMES[t]:sum(p for i,p in probs.items() if metrics[i]['tier']==t) for t in range(4)},'premium_L_D_per_card':sum(p for i,p in probs.items() if metrics[i]['premium_L_D']),'category_mass':{c:sum(p for i,p in probs.items() if metrics[i]['category']==c) for c in CATEGORY_PRIOR},'mean_cards':sum(n*cw for n,cw in counts),'min_card_chance':min(probs.values()),'max_card_chance':max(probs.values())}
  
 # Large seeded Monte Carlo sanity, keeping error tolerances statistical.
 rng=random.Random(67);checks={}
 for name in ('premium_pack','campaign_mix','campaign_fortune','chapter7_legendary','factory_20_review'):
  probs=tables[name];ids=list(probs);draws=rng.choices(ids,weights=list(probs.values()),k=100000);counts=Counter(metrics[i]['tier'] for i in draws);premium_count=sum(metrics[i]['premium_L_D'] for i in draws)
  expected=summary[name]['mass_by_rarity'];assert all(abs(counts[t]/len(draws)-expected[TIER_NAMES[t]])<.007 for t in range(4));assert abs(premium_count/len(draws)-summary[name]['premium_L_D_per_card'])<.007
  checks[name]={'draws':len(draws),'rarity_counts':{TIER_NAMES[t]:counts[t] for t in range(4)},'premium_L_D':premium_count}
 report={'config':CONFIG,'item_rows':len(metrics),'contexts':summary,'seeded_checks':checks,'meta_end_anchors':META_END,'early_staple_anchors':EARLY_STAPLES,'sources':['https://www.reddit.com/r/SuperMechs/comments/1ibc0x2/premium_packs_research/','https://www.reddit.com/r/SuperMechs/comments/1jyqcda','https://community.supermechs.com/topic/10441-an-in-depth-introduction-to-supermechs/']+META_SOURCES,'note':'Role/category strength model; aggregate observations, not original server item-level odds. Runtime uses integer CDF units (1,000,000 conditional per tier); factory proposed separately.'}
 (out/'loot_balance_summary_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(f'{len(metrics)} eligible item-tier starts; {len(summary)} contexts; {sum(s["eligible"] for s in summary.values())} nonzero chances; seeded checks PASS')
 return metrics,tables,report

if __name__=='__main__':generate()
