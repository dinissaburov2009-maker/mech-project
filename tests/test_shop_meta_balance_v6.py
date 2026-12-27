"""Item-specific loot distribution, exact rarity boundaries, game-economy gates.

These are deterministic checks of the actual generated native picker tables
and seeded distribution tests, not measurements of the original server RNG.
"""
from pathlib import Path
import collections,json,math,random,re,statistics,sys
sys.path.insert(0,str(Path('scripts').resolve()))
import offline_catalog as c
import loot_balance_model as m
rows=c.catalog()[0];byid={r['itemID']:r for r in rows}
metrics,free,premium,factory=m.build_model(rows)
assert len(metrics)==466 and len({v['chain'] for v in metrics.values()})==270
assert len(m.META_END)>=40 and len(m.EARLY_STAPLES)>=20
assert all(math.isfinite(x['score']) and 0<=x['score']<=1 and math.isfinite(x['end_fit']) for x in metrics.values())
excluded={r['fullName'] for r in rows if r['type'] in c.EQUIPMENT}-{v['name'] for v in metrics.values()}
assert excluded=={'Fractured Cyber Armor','Hollow Cyber Armor','Rusty Cyber Armor','Sabretooth'}
ctx={x[0]:x for x in m.contexts(metrics,free,premium,factory)}
probs={k:m.distribute(x,metrics)[0] for k,x in ctx.items()}
native=c.generate()
# All random cards are legal level-1 records only; no max-tier ADMIN variants,
# no deprecated gear, no kits/relics mixed into equipment even for Myth food.
for k,q in probs.items():
 assert set(q)<=set(metrics) and math.isclose(sum(q.values()),1,abs_tol=1e-8),k
 assert all(p>0 and byid[i]['displayLevel']==1 and byid[i]['type']!='kit' and not byid[i]['isDeprecated'] for i,p in q.items()),k
 for t,share in enumerate(ctx[k][1]):
  assert math.isclose(sum(p for i,p in q.items() if metrics[i]['tier']==t),share,abs_tol=2e-6),(k,t)
# Exact aggregate rates shared across the original observed rarity contexts.
def share(k,t):return sum(p for i,p in probs[k].items() if metrics[i]['tier']==t)
# All initial gear at a given rarity has the same original material value.
# Conditional meta weighting therefore cannot silently change fodder income.
for t,power in enumerate((400,1760,3500,7400)):
 assert {byid[i]['materialPowerContribution'] for i,x in metrics.items() if x['tier']==t}=={power}
def mean_bp(k):return sum(p*byid[i]['materialPowerContribution'] for i,p in probs[k].items())
assert math.isclose(mean_bp('premium_pack'),4085,abs_tol=1e-8)
assert math.isclose(mean_bp('campaign_mix'),800.1,abs_tol=1e-8)
assert math.isclose(mean_bp('campaign_fortune'),2383.8,abs_tol=1e-8)
assert math.isclose(share('premium_box',3),.15,abs_tol=1e-8)
assert math.isclose(share('premium_pack',3),.15,abs_tol=1e-8)
assert math.isclose(1-(1-share('premium_pack',3))**5,0.5562946875,abs_tol=1e-8)
assert math.isclose(sum(p for i,p in probs['premium_pack'].items() if metrics[i]['premium_L_D']),.066,abs_tol=2e-6)
for k in ('campaign_mix','legacy_unclaimed_mix'):
 assert abs(share(k,2)-.015)<1e-8 and share(k,3)==0
for k in ('timed_free','daily_login_free_box'):
 assert abs(share(k,2)-m.FREE_EPIC_SHARE)<1e-8 and share(k,3)==0
 assert set(i for i,p in probs[k].items() if metrics[i]['tier']==2)=={i for i in metrics if metrics[i]['tier']==2}
assert share('level_epic_card',2)==1 or math.isclose(share('level_epic_card',2),1,abs_tol=1e-8)
assert math.isclose(share('level_premium_card',3),.15,abs_tol=1e-8)
assert m.CONFIG['factory20_natural_epic_transformable_fraction']==.65
assert abs(sum(p for i,p in probs['factory_20_review'].items() if metrics[i]['tier']==2 and metrics[i]['natural']==2 and metrics[i]['end']>=4)/.8-.65)<2e-6
# Real native AS3 branch boundaries and per-context CDFs.
assert 'rarityRoll<FREE_COMMON?COMMON:rarityRoll<FREE_RARE_END?RARE:EPIC' in native
assert 'pool===COMMON?"free0":pool===RARE?"free1":"free2"' in native
assert 'FREE_RARE_END:Number=0.985' in native
assert 'weightedPick("chapter3",itemRoll)' in native
assert 'private static const FACTORY_WEIGHTS:Object=' in native
assert 'pendingCards&&id==3?1001:id' in Path('scripts/fix_admin_ui.py').read_text()
wrap=Path('scripts/fix_admin_ui.py').read_text()
assert 'earnedCampaign?int(earnedCampaign[j]):savedCards?int(savedCards[j])' in wrap
assert 'unclaimed&&id==1000?OfflineCatalog.campaignMixPick' in wrap
assert 'OfflineCatalog.boxPick(free,id==5' in wrap
# The new weighting is account independent and never removes a high-end
# part from any legal pool. Compare like-for-like Legendary cards, not
# per-box chance across different box types.
def L(name):
 return next(i for i,v in metrics.items() if v['tier']==3 and v['name']==name)
def sample_mean(q,natural):
 return statistics.mean(p for i,p in q.items() if metrics[i]['tier']==3 and metrics[i]['natural']==natural)
for k,q in probs.items():
 if share(k,3)>0 and all(any(metrics[i]['tier']==3 and metrics[i]['natural']==t for i in q) for t in (2,3)):
  assert sample_mean(q,2)>1.25*sample_mean(q,3),(k,sample_mean(q,2),sample_mean(q,3))
  for cat in m.CATEGORY_PRIOR:
   e=[p for i,p in q.items() if metrics[i]['tier']==3 and metrics[i]['natural']==2 and metrics[i]['category']==cat]
   l=[p for i,p in q.items() if metrics[i]['tier']==3 and metrics[i]['natural']==3 and metrics[i]['category']==cat]
   if e and l:assert statistics.mean(e)>statistics.mean(l),(k,cat)
  assert all(q[L(strong)]<q[L(other)] for strong,other in (
    ('Damaged Armor Annihilator','Advanced Repulser'),
    ('Swoop','Windforge'),
    ('Unstable Power Cell','Bulldog'),
    ('Molten Platinum Vest','Archimonde'),
    ('Quad Core Booster','Combined Storage Unit'),
  )),k
  # The most powerful natural Legendary cannot fall to a practically zero
  # probability due to role normalization or rounding. Bound each pool.
  l=[p/share(k,3) for i,p in q.items() if metrics[i]['tier']==3]
  assert min(l)>0.001 and max(l)/min(l)<8,(k,min(l),max(l))
# Confirm individual long-term value and all three element-specific light
# resistance-destroyer families, not physical-only arbitrary weighting.
for name in ('Damaged Armor Annihilator','Fructured Basalt Annihilator','Broken Blizzard Annihilator'):
 i=L(name);r=byid[i]
 assert r['weight']==8 and r['costEnergy']==0 and r['costHeat']==0
 assert metrics[i]['score']>=.90
# The factory's Power Unit recipe is Common/Rare only; other source
# original data still includes all higher rarity upgrade kits.
ft=m.factory_probability_tables(rows);assert set(ft)==set(range(1,21))
assert {byid[i]['specialStatus'] for i in ft[15]}=={0,1}
assert sum(p for i,p in ft[15].items() if byid[i]['specialStatus']==1)==.2
assert any(r['fullName']=='Power Unit' and r['specialStatus']==3 and r['displayLevel']==1 for r in rows)
# Sample all random contexts (including all recipes) to check broad
# distribution and actual ability to draw both ordinary and meta gear.
rng=random.Random(52067);total=0
for k,q in probs.items():
 ids=list(q);draws=rng.choices(ids, weights=[q[i] for i in ids], k=50_000);total+=len(draws)
 cnt=collections.Counter(metrics[i]['tier'] for i in draws)
 for t in range(4):
  expected=share(k,t)
  if expected in (0,1):assert cnt[t]==round(expected*len(draws)),(k,t)
  else:assert abs(cnt[t]/len(draws)-expected)<max(.004,5*math.sqrt(expected*(1-expected)/len(draws))),(k,t)
print(f'PASS v6: {len(metrics)} legal tier starts, {len(probs)} real equipment contexts plus kit recipe, {total:,} sampled cards; natural E-start Legendary more common per item than L-start in all shared sources, meta rarity/limits, exact compiled native route and no reroll.')
