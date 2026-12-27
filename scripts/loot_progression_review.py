"""Reproducible inventory-progression sensitivity audit (simulation, not live pacing).

Uses exactly the local chest distributions. Activity assumptions intentionally
bracket different player styles, not a reconstruction of actual F2P income.
Compare equal-per-item vs current strength weights while preserving exact tier
mass, and measure identity duplicates, item-chain growth and role availability.
No actual purchase/ad, no profile access, no changes to native runtime.
"""
import csv,json,sys
from pathlib import Path
import numpy as np
from collections import Counter,defaultdict
from offline_catalog import catalog

ROOT=Path('data'); OUT=ROOT/'loot_progression_review.json'
N=6000; DAYS=(7,30,90)
# daily free cards, expected arena win mix cards, campaign mix cards, fortune
# box frequency, premium pack interval, season rank (held constant by scenario).
STYLES={
 'casual':dict(free=2,arena=2,campaign=3,fortune_period=7,pack_period=21,season=25,arena_ctx='arena_daily_mix_2_cards'),
 'regular':dict(free=3,arena=6,campaign=8,fortune_period=3,pack_period=10,season=15,arena_ctx='arena_daily_mix_3_cards'),
 'active':dict(free=4,arena=15,campaign=16,fortune_period=1,pack_period=5,season=7,arena_ctx='arena_daily_mix_3_cards'),
}
def prep():
 rows=list(csv.DictReader(open(ROOT/'loot_item_strength_review.csv',encoding='utf-8-sig')))
 raw={r['itemID']:r for r in catalog()[0]}; ids=np.array([int(r['id']) for r in rows]); byid={i:j for j,i in enumerate(ids)}
 p=defaultdict(lambda:np.zeros(len(rows),float))
 for r in csv.DictReader(open(ROOT/'loot_item_chances_review.csv',encoding='utf-8-sig')):
  p[r['box_context']][byid[int(r['item_id'])]]=float(r['chance_per_card_pct'])/100
 for k in p:p[k]/=p[k].sum()
 tiers=np.array([int(r['tier']) for r in rows]);base={}
 for k,x in p.items():
  b=np.zeros_like(x)
  for t in range(4):
   mask=(tiers==t)&(x>0)
   if mask.any():b[mask]=x[mask].sum()/mask.sum()
  base[k]=b
 previous={}
 if len(sys.argv)>1:
  old=json.loads(Path(sys.argv[1]).read_text())['tables']
  for name,table in old.items():
   arr=np.zeros(len(rows),float)
   for item,chance in table.items():arr[byid[int(item)]]=chance
   previous[name]=arr/arr.sum()
 return rows,raw,ids,p,base,tiers,previous
def stat(x):return {'p10':round(float(np.quantile(x,.10)),2),'median':round(float(np.median(x)),2),'p90':round(float(np.quantile(x,.90)),2),'mean':round(float(np.mean(x)),2)}
def summarise(inv,rows,raw,ids,tiers):
 present=inv>0; total=inv.sum(1);unique=present.sum(1)
 chains=np.array([int(r['chain']) for r in rows]); uniq_chain=np.zeros(len(inv),int)
 for c in set(chains):uniq_chain+=present[:,chains==c].any(1)
 cat=np.array([r['category'] for r in rows]); dtyp=np.array([raw[int(i)]['damageType'] for i in ids])
 score=np.array([float(r['score']) for r in rows])
 natural=np.array([r['premium_L_D']=='True' for r in rows]);weights=np.array([raw[int(i)]['weight'] for i in ids])
 end=np.array([int(r['end']) for r in rows])
 body=(cat=='torso');leg=(cat=='leg');side=(cat=='sideWeapon');top=(cat=='topWeapon');drone=(cat=='drone');module=(cat=='module')
 # Minimum exemplar coherent chassis/side/top/drone, with at least one damage
 # type shared by the three attack slots. This is inventory feasibility, not
 # combat readiness. No assumed notion of optimal stats or upgrades.
 def lightest(mask):
  return np.min(np.where(present[:,mask],weights[mask],9999),axis=1) if mask.any() else np.full(len(inv),9999)
 chassis=lightest(body)+lightest(leg)+lightest(module)
 archetypes=[];potential=[];two_weapons=[]
 viable=end>=4
 for typ in (1,2,3):
  w=chassis+lightest(side&(dtyp==typ))+lightest(top&(dtyp==typ))+lightest(drone&(dtyp==typ))
  archetypes.append(w<=1000)
  # Long-run coherent build using only transformable equipment, with actual
  # owned quantities and the weight cap. Never call this a battle win rate.
  ep_mask=viable&(score>=.42)
  ew=lightest(body&ep_mask)+lightest(leg&ep_mask)+lightest(module&ep_mask)+lightest(side&(dtyp==typ)&ep_mask)+lightest(top&(dtyp==typ)&ep_mask)+lightest(drone&(dtyp==typ)&ep_mask)
  potential.append(ew<=1000)
  two_weapons.append((inv[:,(side|top)&(dtyp==typ)&viable].sum(1)>=2)&(ew<=1000))
 coverage={key:round(float(present[:,mask].any(1).mean()*100),2) for key,mask in [('torso',body),('legs',leg),('side',side),('top',top),('drone',drone),('module',module)]}
 l_s=(tiers==3)&(score>=.83);l_end=(tiers==3)&(end>=4)
 # Module availability at final transform endpoint, assuming potential only.
 # This intentionally does NOT assume players have materials to level them.
 endpoint=[raw[int(r['endpoint_id'])] for r in rows]
 def ep(k):return np.array([x[k] for x in endpoint])
 demand={'hp':module&((ep('HPBase')+ep('HPAddon'))>=100),
         'energy_cap':module&(ep('energyBase')>=40),'heat_cap':module&(ep('heatBase')>=40),
         'energy_regen':module&(ep('energyAddon')>=15),'heat_cooling':module&(ep('heatAddon')>=15),
         'physical_resist':module&(ep('resist1')>=10),'explosive_resist':module&(ep('resist2')>=10),'electric_resist':module&(ep('resist3')>=10)}
 module_coverage={k:round(float(present[:,mask].any(1).mean()*100),2) for k,mask in demand.items()}
 # Quality and duplicate demand for premium modules, separately from raw S rank.
 names=np.array([r['name'] for r in rows])
 named=['Platinum Plating','Quad Core Booster','Overload Preventor','Combined Engine Unit','Platinum Fortress','Plasma Fortress','Energy Fortress']
 named_acq={name:{'one_plus_pct':round(float((inv[:,names==name].sum(1)>=1).mean()*100),2),'two_plus_pct':round(float((inv[:,names==name].sum(1)>=2).mean()*100),2)} for name in named}
 return {'cards':stat(total),'unique_variants':stat(unique),'unique_chains':stat(uniq_chain),'duplicates_pct':stat(100*(total-unique)/np.maximum(total,1)),'legendary_cards':stat(inv[:,tiers==3].sum(1)),
 'natural_legendary_transformable_cards':stat(inv[:,natural].sum(1)),'legendary_s_percent':round(float(present[:,l_s].any(1).mean()*100),2),
 'legendary_transformable_percent':round(float(present[:,l_end].any(1).mean()*100),2),'six_slot_coverage_pct':coverage,
 'same_type_six_slot_weight_fit_pct':[round(float(x.mean()*100),2) for x in archetypes],'any_same_type_weight_fit_pct':round(float(np.logical_or.reduce(archetypes).mean()*100),2),
 'all_three_weight_fit_pct':round(float(np.logical_and.reduce(archetypes).mean()*100),2),'transformable_coherent_fit_pct':round(float(np.logical_or.reduce(potential).mean()*100),2),'transformable_two_weapons_fit_pct':round(float(np.logical_or.reduce(two_weapons).mean()*100),2),'module_endpoint_role_coverage_pct':module_coverage,'named_module_inventory_pct':named_acq}
def simulate():
 rows,raw,ids,weighted,base,tiers,previous=prep();result={}
 for style,a in STYLES.items():
  season=next(k for k in weighted if k.startswith(f"arena_season_rank_{a['season']}_"))
  result[style]={'assumptions':a,'checkpoints':{}}
  def counts(d):return {'timed_free':d*a['free'],a['arena_ctx']:d*a['arena'],'campaign_mix':d*a['campaign'],'campaign_fortune':2*(d//a['fortune_period']),'premium_pack':5*(d//a['pack_period']),season:3*(d//7)}
  for name,probabilities in [('equal_within_rarity',base)]+([('weighted_v5',previous)] if previous else [])+[('weighted_v6',weighted)]:
   rng=np.random.default_rng(20261226);inv=np.zeros((N,len(ids)),np.int32);prev=0
   for day in DAYS:
    pa=counts(prev);now=counts(day)
    for k,n in now.items():
     if n>pa[k]:inv+=rng.multinomial(n-pa[k],probabilities[k],size=N).astype(np.int32)
    result[style]['checkpoints'].setdefault(str(day),{})[name]=summarise(inv,rows,raw,ids,tiers);prev=day
 return {'profiles_per_scenario':N,'scenarios':result,'method':'Synthetic inventory-only sensitivity test. Daily counts and pack intervals are illustrative; not claimed as real F2P earnings. Excludes upgrades, quests/factory/economy gates, skill, fights, items already owned and guaranteed kits. Equal and v6 preserve identical rarity mass; v5 is previous native model, which lacks Epic in free boxes. Same-element 6-slot and transformable-coherent fit are inventory potential, not full competitive build.'}
if __name__=='__main__':
 result=simulate();OUT.write_text(json.dumps(result,indent=2)+'\n')
 for style,s in result['scenarios'].items():
  for day,t in s['checkpoints'].items():
   w=t['weighted_v6'];b=t.get('weighted_v5',t['equal_within_rarity'])
   print(style,day, 'cards',w['cards']['median'],'legendary',w['legendary_cards']['median'],'S chance',w['legendary_s_percent'],'vs',b['legendary_s_percent'],'coherent fit',w['any_same_type_weight_fit_pct'],'vs',b['any_same_type_weight_fit_pct'],'dups',w['duplicates_pct']['median'],'vs',b['duplicates_pct']['median'])
