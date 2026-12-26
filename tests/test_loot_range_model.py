"""Audit exact native displayed firing ranges in the estimated weighting model."""
import sys
from pathlib import Path
sys.path.insert(0,'scripts')
from offline_catalog import catalog
from loot_balance_model import native_range
native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/mobiles/BMToolTip.as').read_text()
assert 'param1.rangeBase + 1 + " - " + (param1.rangeBase + param1.rangeAddon)' in native
rows=catalog()[0]; lookup={(r['fullName'],r['specialStatus']):r for r in rows if r['displayLevel']==1}
for name,tier,bounds in [('Abomination',3,(2,4)),('Lightning Recoiler',3,(1,2)),('Corrupt Light',1,(3,6)),('Cockpit Burner',3,(7,7)),('Platinum Grappling Hook',3,(2,9))]:
 assert native_range(lookup[name,tier])==bounds,(name,native_range(lookup[name,tier]))
for r in rows:
 if r['type'] in ('sideWeapon','topWeapon') and r['rangeAddon']>0 and r['rangeBase']<9:
  lo,hi=native_range(r);assert lo<=hi and lo>=1 and hi<=9
print('PASS: native minimum range offset and exact sample bounds')
