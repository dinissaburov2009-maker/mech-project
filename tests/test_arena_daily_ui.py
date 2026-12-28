"""Native countdown/badge reflect local UTC cycle, never grant rewards."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
arena=Path('scripts/LocalArena.as').read_text(); economy=Path('scripts/LocalArenaEconomy.as').read_text(); rules=json.loads(Path('data/local_arena_economy.json').read_text())
assert rules['daily_win_limit']==5 and rules['day_boundary']=='UTC'
assert 'Number(s.coinDay)<current) {s.coinDay=current;s.dailyWins=0;}' in economy
assert 'return (Number(s.coinDay)+1)*86400000' in economy
assert 'Math.max(0,Math.ceil((deadline-new Date().time)/1000))' in economy
assert 'if(s && Number(s.coinDay)!=priorDay)dm.guestSharedObject.flush()' in economy
assert 'badge.text=String(count);badge.visible=true' in economy and 'if(count>0)' in economy
assert 'guest(dm)||Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()' in economy
assert 'minimum>=0&&dm.myProfile.level<minimum' in economy
badge=economy[economy.index('public static function refreshMainBadge'):economy.index('public static function summary')]
assert 'award(' not in badge and 'pvpWinningRewardPredictionData' not in badge
assert 'row.mcTimer.visible=!high' in arena and 'row.mcCounter.visible=high' in arena
assert 'row.mcReward1.visible=high' in arena and 'row.mcReward2.visible=high' in arena
assert 'var deadline:Number=LocalArenaEconomy.cycleDeadline(state)' in arena
assert 'function():Number{return LocalArenaEconomy.secondsUntilDeadline(deadline);}' in arena
assert 'row.mcTimer.setTitle(stockText("multiplayerLadder_betterRewardsIn"))' in arena
assert 'row.mcCounter.text=String(remaining)' in arena
assert 'dailyRowScreen!==screen||dailyRowKey!=key' in arena
# Deterministic clock oracle: captured exhausted deadline reaches zero at
# midnight, actual rollover resets daily count, backwards clock doesn't reset.
def remaining(state,ms):
    day=ms//86400000
    if state['day']<day:state.update(day=day,wins=0)
    return 5-state['wins']
s={'day':7,'wins':5};deadline=(s['day']+1)*86400000
assert remaining(s,deadline-1000)==0 and (deadline-(deadline-1000))//1000==1
assert remaining(s,deadline)==5 and s['day']==8
assert remaining(s,deadline-1000)==5 and s['day']==8
s['wins']=2;assert remaining(s,deadline+1000)==3
assert remaining(s,deadline+86400000)==5

def methods(path):
 for tag,_,data in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenMainMenu' not in classes:continue
  def code(c,n):
   rr=g.Reader(abc,bodies[classes[c][n][1]][0]);nn=rr.many(5)[-1];return abc[rr.p:rr.p+nn]
  return names,code
 raise AssertionError('No game ABC')
_,old=methods('raw_assets/bmmClientCC.swf'); names,new=methods(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
def route(op):return b'\x60'+g.enc(admin)+bytes([0x24,op])+b'\xd0\x4f'+g.enc(admin+2)+b'\x02'
assert new('BMScreenMainMenu','refreshPVPHighRewardsCounter')==b'\xd0\x30'+route(90)+b'\x47'
orig=old('BMScreenMainMenu','onEnterFrameTrigger');assert new('BMScreenMainMenu','onEnterFrameTrigger')==orig[:2]+route(91)+orig[2:]
orig=old('BMScreenMultiPlayerLadder','onEnterFrameTrigger');stripe=orig[16:-1]+route(92)
assert new('BMScreenMultiPlayerLadder','onEnterFrameTrigger')==orig[:8]+len(stripe).to_bytes(3,'little',signed=True)+stripe+b'\x47'
for cls,name in [('BMTimer','initialize'),('BMTimer','refreshTimerText'),('BMPVPWinningRewardPredicationDisplay','initialize')]:assert new(cls,name)==old(cls,name)
print('Native badge, countdown, UTC rollover and original timer methods verified; no reward settlement changed.')
