"""Guarantee the owner's strict natural rarity ordering in every source."""
import math,sys,statistics
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
import loot_balance_model as m
metrics,free,premium,factory=m.build_model()
assert m.CONFIG['version']==7
checks=[]
for context in m.contexts(metrics,free,premium,factory):
 name,rarities,count,ids,pressure=context
 p,_=m.distribute(context,metrics)
 l=[v for i,v in p.items() if metrics[i]['tier']==3 and metrics[i]['natural']==3]
 e=[v for i,v in p.items() if metrics[i]['tier']==3 and metrics[i]['natural']==2]
 if not (l and e):continue
 ratio=max(l)/min(e)
 assert ratio<=.95+1e-10,(name,ratio)
 assert math.isclose(sum(v for i,v in p.items() if metrics[i]['tier']==3),rarities[3],abs_tol=1e-8)
 assert math.isclose(sum(v for i,v in p.items() if metrics[i]['premium_L_D']),rarities[3]*.44,abs_tol=2e-6),(name,ratio)
 assert statistics.mean(e)>1.3*statistics.mean(l)
 checks.append((name,ratio))
assert len(checks)==19
# Actual native integer CDF exact grouping is separately decoded from SWF.
for k,flat in m.runtime_tables().items():
 if not k.endswith('3'):continue
 last=0;counts={}
 for i,e in zip(flat[::2],flat[1::2]):counts[i]=e-last;last=e
 natural_l=[n for i,n in counts.items() if metrics[i]['natural']==3]
 natural_e=[n for i,n in counts.items() if metrics[i]['natural']==2]
 if natural_l and natural_e:
  assert max(natural_l)<=.95*min(natural_e),k
  assert sum(n for i,n in counts.items() if metrics[i]['premium_L_D'])==440000
print('PASS: all',len(checks),'Legendary sources strictly separate L-start vs E-start, max/min=',max(v for _,v in checks),'and preserve exact general Legendary and transformable L-start mass.')
