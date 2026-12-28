"""Bounded local native-picker watchdog uses actual 30 tick clock; source/model only."""
from pathlib import Path
p=Path('scripts/LocalArenaMatch.as').read_text()
s=p[p.index('private static function watchPickClock'):p.index('private static function start():void')]
assert 'id!=matchID||phase!="pick"' in s and 'getTimer()' in s
assert 'pickNativeTicks<30&&since<5000' in s and 'pickNativeTicks>=30&&since<750' in s
assert 'elapsed<90000' in s and 'watchPickClock(matchID);},1000)' in s
assert 'pickerPoint("pickTimeout");cancelSearch();' in s
assert 'if(phase=="pick"){pickNativeTicks++;pickNativeTickAt=getTimer();}' in p
assert 'pickNativeTicks=0;pickClockStart=getTimer();pickNativeTickAt=pickClockStart;' in p
# Exact source predicate, clock tick spacing from normal to heavily lagged.
def wait(elapsed,since,ticks,scope=True):
 return scope and 0<=elapsed<90000 and since>=0 and ((ticks<30 and since<5000) or (ticks>=30 and since<750))
for gap in range(1000,3100,50):
 ticks=0;last=0;clock=0
 for wall in range(30000,92000,1000):
  while (ticks+1)*gap<=wall and ticks<31:
   ticks+=1; last=ticks*gap
  keep=wait(wall,wall-last,ticks)
  if not keep:
   assert ticks>=30 or wall>=90000
   assert wall<=90000
   break
 else: raise AssertionError('watchdog unbounded')
assert wait(30000,1000,18) and not wait(30000,6000,18)
assert wait(30000,0,30) and not wait(31000,1000,30)
assert not wait(30000,0,10,False) and not wait(90000,0,29)
print('PASS bounded original 30-tick watchdog; 42 native cadence profiles, lag/stall/ready grace/stale cases; Android pending')
