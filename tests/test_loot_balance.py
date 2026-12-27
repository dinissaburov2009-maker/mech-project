"""Review of item-specific weighted native box picker; original rarity stays fixed."""
import sys,math,json,csv,random,collections,re
from pathlib import Path
sys.path[:0]=['scripts','tools']
from offline_catalog import catalog,drop_pools,generate as generate_catalog
from loot_balance_model import build_model,runtime_tables,contexts,distribute,CDF_SCALE,quantize,CONFIG
rows,_,_=catalog();by_id={r['itemID']:r for r in rows};m,f,p,fac=build_model(rows);assert len(m)==466 and set(m)==set(f+p)
assert all(by_id[i]['displayLevel']==1 and by_id[i]['type']!='kit' and not by_id[i]['isDeprecated'] for i in m)
assert by_id[25656]['specialStatus']==2 and 11711 not in m # guaranteed boss Power Unit remains separate
expected=runtime_tables(rows);src=generate_catalog()
blob=re.search(r'private static const LOOT_WEIGHTS:Object=(\{[^\n]+\});',src).group(1)
actual=json.loads(blob);assert actual==expected
pool=[{i for i in m if m[i]['tier']==t} for t in range(4)]
for key,flat in actual.items():
 tier=int(key[-1]);ids=flat[::2];cdf=flat[1::2];assert set(ids)==pool[tier] and len(ids)==len(set(ids)) and cdf[-1]==CDF_SCALE and cdf[0]>0 and all(a<b for a,b in zip(cdf,cdf[1:]));assert all(by_id[i]['specialStatus']==tier for i in ids)
 # Mirror AS3 integer binary search, including exact bucket edges.
 def pick(target):
  lo,hi=0,len(ids)-1;target=max(0,min(CDF_SCALE-1,target))
  while lo<hi:
   mid=(lo+hi)//2
   if target<cdf[mid]:hi=mid
   else:lo=mid+1
  return ids[lo]
 assert pick(-1)==ids[0] and pick(CDF_SCALE)==ids[-1]
 for j,i in enumerate(ids):assert pick(0 if j==0 else cdf[j-1])==i and pick(cdf[j]-1)==i
for use in ('free0','free1','free2','premium2','premium3','mix0','mix1','mix2','fortune0','fortune1','fortune2','fortune3','season0','season1','season2','season3','chapter3'):assert use in actual
assert 'private static function weightedPick' in src and 'weightedPick("season"+tier,roll)' in src and 'weightedPick("chapter3",itemRoll)' in src
assert 'rarityRoll<(pack?PACK_LEGENDARY:BOX_LEGENDARY)?LEGENDARY:EPIC' in src
assert 'rarityRoll<0.725?COMMON:rarityRoll<0.985?RARE:EPIC' in src
assert 'rarityRoll<0.053?COMMON:rarityRoll<0.683?RARE:rarityRoll<0.963?EPIC:LEGENDARY' in src
assert 'chapterRewardContains' in src and 'specialRoll<0.03' in src
# Match each actual integer CDF distribution to model export per-card. Context
# rarity draws are independent, and special ID6 boost is a separate roll.
def conditional(key):
 a=actual[key];return {a[j]: (a[j+1]-(a[j-1] if j else 0))/CDF_SCALE for j in range(0,len(a),2)}
for ctx in contexts(m,f,p,fac):
 name,tiers,counts,ids,pressure=ctx;probs,_=distribute(ctx,m);assert abs(sum(probs.values())-1)<1e-8
 if name.startswith('factory_'):continue
 if name in ('timed_free','daily_login_free_box'):prefix='free'
 elif name in ('premium_box','premium_pack','daily_login_premium_box','level_epic_card','level_premium_card','chapter_premium_pack','chapter_premium_box_vandal'):prefix='premium'
 elif name in ('campaign_mix','legacy_unclaimed_mix'):prefix='mix'
 elif name in ('campaign_fortune','timed_fortune','campaign_first_boss_random_card'):prefix='fortune'
 elif name.startswith('arena_'):prefix='season'
 elif name.startswith('chapter6') or name.startswith('chapter7'):prefix='chapter'
 else:raise AssertionError(name)
 expected_probs={}
 for t,share in enumerate(tiers):
  if not share:continue
  q=conditional(prefix+str(t))
  if name=='chapter_premium_box_vandal' and t==2:q={i:z*.97+(.03 if i==25656 else 0) for i,z in q.items()}
  for i,v in q.items():expected_probs[i]=v*share
 assert probs.keys()==expected_probs.keys() and max(abs(probs[i]-expected_probs[i]) for i in probs)<1e-10,name
# Explicit calibration from 2025 sample: ~15% L, ~6.6% transformable L-start.
prem=next(ctx for ctx in contexts(m,f,p,fac) if ctx[0]=='premium_pack');probs,_=distribute(prem,m)
assert abs(sum(v for i,v in probs.items() if m[i]['tier']==3)-.15)<1e-9
assert abs(sum(v for i,v in probs.items() if m[i]['premium_L_D'])-.066)<2e-6
byname={x['name']:i for i,x in m.items() if x['tier']==3}
for strong,weak in [('Platinum Plating','Combined Storage Unit'),('Swoop','Windforge'),('Molten Platinum Vest','Revenant'),('Bunker Shell','Advanced Repulser')]:
 assert m[byname[strong]]['score']>m[byname[weak]]['score'] and probs[byname[strong]]<probs[byname[weak]],(strong,weak)
print('PASS: all weighted native CDFs, exact legal IDs, boundaries, contexts, unchanged rarity mass and bounded power differentiation')
