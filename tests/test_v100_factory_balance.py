"""Exact local CDF/rate direction gates for v100, not proof of server odds."""
from pathlib import Path
import sys,json,re,statistics
from collections import defaultdict
sys.path.insert(0,str(Path('scripts').resolve()))
import offline_catalog as c
import loot_balance_model as m
rows=c.catalog()[0];by={r['itemID']:r for r in rows};metrics,free,premium,factory=m.build_model(rows)
runtime=m.runtime_tables(rows);ft=m.factory_runtime_tables(rows)
as3=c.generate();encoded=json.loads(re.search(r'private static const FACTORY_WEIGHTS:Object=(\{[^\n]+\});',as3).group(1));assert encoded==ft and len(ft)==20
for key,table in ft.items():
 n=int(key);assert set(table[::2])==set(factory[n]) and table[-1]==m.CDF_SCALE
 prev=0;mass=defaultdict(int)
 for i,e in zip(table[::2],table[1::2]):
  assert e>prev and by[i]['displayLevel']==1 and not by[i]['isDeprecated'];mass[by[i]['specialStatus']]+=e-prev;prev=e
 assert tuple(mass[t] for t in range(4))==m.factory_masses(n,factory[n],{i:by[i]['specialStatus'] for i in factory[n]})
assert m.factory_masses(14,factory[14],{i:by[i]['specialStatus'] for i in factory[14]})==(900000,100000,0,0)
assert m.factory_masses(15,factory[15],{i:by[i]['specialStatus'] for i in factory[15]})==(800000,200000,0,0)
assert m.factory_masses(19,factory[19],{i:by[i]['specialStatus'] for i in factory[19]})==(0,0,1000000,0)
assert m.factory_masses(20,factory[20],{i:by[i]['specialStatus'] for i in factory[20]})==(0,0,800000,200000)
for key,t in list(runtime.items())+[("factory20",ft['20'])]:
 prev=0;groups=defaultdict(list)
 for i,e in zip(t[::2],t[1::2]):
  if metrics.get(i,{}).get('tier')==3:groups[metrics[i]['natural']].append(e-prev)
  prev=e
 if groups[2] and groups[3]:assert statistics.mean(groups[3])<statistics.mean(groups[2]),key
for name,tier,bp,gold in [('Frantic Brute',2,809990,1527131),('Platinum Plating',3,905390,2129020)]:
 r=next(v for v in metrics.values() if v['name']==name and v['tier']==tier);assert r['upgrade_power']==bp and r['upgrade_gold']==gold,(name,r)
print('PASS: exact 20 factory CDFs, unchanged legal IDs, pure-L average lower than E-start Legendary in all shared sources, native cumulative costs.')
