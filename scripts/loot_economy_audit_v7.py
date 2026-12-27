"""Generate review artifacts from the same CDFs as the native game.

No player profile or external account fields are read. The JSON is compact
and reproducible, while the full per-item CSV can be regenerated with
scripts/loot_balance_model.py. Previous v5 comparison is optional.
"""
import csv,json,math,random,statistics,sys
from collections import Counter
from pathlib import Path
from loot_balance_model import build_model,contexts,distribute,factory_probability_tables,CONFIG,TIER_NAMES
from offline_catalog import catalog,EQUIPMENT

def report(previous=None):
 rows=catalog()[0];by={r['itemID']:r for r in rows}
 m,free,premium,factory=build_model(rows)
 tables={c[0]:distribute(c,m)[0] for c in contexts(m,free,premium,factory)}
 ft=factory_probability_tables(rows)
 audit=json.loads(Path('data/factory_audit.json').read_text())
 rng=random.Random(67);counts={}
 for n,q in ft.items():
  info=audit['recipes'][str(n)]
  info['eligible']=len(q)
  if previous and str(n) in previous:
   info['previous_v5_rarity']=previous[str(n)]['new_rarity']
   info['previous_v5_bp_mean']=previous[str(n)]['new_bp_mean']
  info['new_rarity']={str(t):sum(p for i,p in q.items() if by[i]['specialStatus']==t) for t in range(4)}
  bp=sum(p*by[i]['materialPowerContribution'] for i,p in q.items())
  info['new_bp_mean']=bp;info['new_bp_per_gold']=bp/info['price_gold']
  info['source_basis']='exact captured price/time/UI; local evidence-weighted probabilities'
  if n==14:info['source_basis']+='; new 10% Rare estimate based on Ultra Cheap community report'
  if n==15:info['source_basis']+='; Community Common/Rare-only Power Unit reports'
  if n==20:info['source_basis']+='; 20% L observed estimate and 65% natural E-transformable Epic estimate'
  ids=list(q);draws=rng.choices(ids,weights=list(q.values()),k=50000)
  counts[str(n)]=dict(Counter(by[i]['specialStatus'] for i in draws))
 audit['seeded_draws_per_recipe']=50000;audit['seeded_tier_counts']=counts
 audit['recipe15_alternative_C_R_only_sensitivity']={'C':.8,'R':.2,'E':0,'L':0,'mean_BP':2160,'BP_per_gold':.36,'note':'installed v6; prior E/L tails unsupported, C/R split estimated'}
 audit['runtime_atomicity']='Exact static CDF; same existing atomic charge, collect, capacity check, rollback, and profile save. Prior earned fixed kits unaffected.'
 q=ft[20]
 def group(cat):
  a=[p for i,p in q.items() if m[i]['tier']==3 and m[i]['natural']==3 and (cat=='all' or m[i]['category']==cat)]
  b=[p for i,p in q.items() if m[i]['tier']==3 and m[i]['natural']==2 and (cat=='all' or m[i]['category']==cat)]
  if not a or not b:return None
  return {'L_count':len(a),'E_count':len(b),'L_mean_pct':statistics.mean(a)*100,'E_mean_pct':statistics.mean(b)*100,'ratio':statistics.mean(a)/statistics.mean(b)}
 audit['recipe20_natural_L_mean_vs_E']={k:g for k in ('all','torso','leg','sideWeapon','topWeapon','drone','module','utility') if (g:=group(k))}
 audit['sources']=list(dict.fromkeys(audit['sources']+['https://www.reddit.com/r/SuperMechs/comments/udmofb/','https://www.reddit.com/r/SuperMechs/comments/qqp4y7/','https://www.reddit.com/r/SuperMechs/comments/xz9bce/']))
 Path('data/factory_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
 fields=list(audit['recipes']['1'])
 if previous:fields+= [k for k in ('previous_v5_rarity','previous_v5_bp_mean') if k not in fields]
 with Path('data/factory_recipe_audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
  for info in audit['recipes'].values():w.writerow(info)
 # Exact per-card acquisition examples, expectation not guarantee.
 q=tables['premium_pack'];qL={i:p for i,p in q.items() if m[i]['tier']==3}
 names=['Damaged Armor Annihilator','Fructured Basalt Annihilator','Broken Blizzard Annihilator','Swoop','Red Rain','Valiant Sniper','Quad Core Booster','Overload Preventor','Combined Engine Unit','Platinum Plating','Maximum Protector','Defence Matrix','Molten Platinum Vest','Frantic Brute','Nightfall','Windforge','Greedy','Advanced Repulser','Combined Storage Unit','Unstable Power Cell']
 picks={}
 for name in names:
  i=next(i for i,x in m.items() if x['name']==name and x['tier']==3);p=qL[i];pack=1-(1-p)**5
  picks[name]={'id':i,'natural_rarity':TIER_NAMES[m[i]['natural']],'score':m[i]['score'],'premium_per_card_pct':100*p,'premium_pack_pct':100*pack,'premium_packs_expected_for_one':1/pack,'15_packs_pct':100*(1-(1-p)**75),'factory20_per_card_pct':100*ft[20].get(i,0)}
 excluded=sorted({r['fullName'] for r in rows if r['type'] in EQUIPMENT}-{x['name'] for x in m.values()})
 assert excluded==['Fractured Cyber Armor','Hollow Cyber Armor','Rusty Cyber Armor','Sabretooth']
 # These special four have no C/R/E/L version; do not make them ordinary
 # Legendary drops. All remain valid original catalog/admin gear.
 assert all({r['specialStatus'] for r in rows if r['fullName']==name}=={4,10} for name in excluded)
 pL=sum(qL.values());pP=sum(p for i,p in qL.items() if m[i]['premium_L_D'])
 d={
 'version':CONFIG['version'],'legal_equipment_card_starts':len(m),'equipment_families':len({v['chain'] for v in m.values()}),'active_equipment_families':len({r['fullName'] for r in rows if r['type'] in EQUIPMENT}),
 'mythical_only_families_excluded_from_box_pools':excluded,'random_equipment_contexts':len(tables),'power_kit_recipe':ft[15],
 'premium_pack':{'card_count':5,'chance_legendary_per_card':pL,'chance_natural_premium_per_card':pP,'expected_legendary_per_pack':5*pL,'chance_at_least_one_legendary_per_pack':1-(1-pL)**5,'chance_at_least_one_natural_premium_per_pack':1-(1-pP)**5,'E_start_L_mean_card_pct':100*statistics.mean(p for i,p in qL.items() if m[i]['natural']==2),'L_start_L_mean_card_pct':100*statistics.mean(p for i,p in qL.items() if m[i]['natural']==3)},
 'item_examples':picks,
 'guaranteed_sources':{'level_200':11841,'level_250':13301,'first_boss_fortune_fixed_epic_power_unit':11711},
 'note':'Local estimates using exact original ItemCache and observed rarity aggregates; no player-specific luck or guarantee; no claim exact hidden server odds; only active local sources. Real-money offers, clan server-only rewards, and ad bonus cards not fabricated.'
 }
 Path('data/loot_economy_audit_v7.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
 print('V7 strict item economy: ',d['premium_pack']);print('factory 15:',ft[15]);print('excluded special:',excluded)
if __name__=='__main__':
 previous=json.loads(Path(sys.argv[1]).read_text())['recipes'] if len(sys.argv)>1 else None
 report(previous)
