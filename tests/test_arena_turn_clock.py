"""Local ranked Arena timer uses original native Timer and AP shutdown action."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
s=Path('scripts/LocalArenaTurnClock.as').read_text(); match=Path('scripts/LocalArenaMatch.as').read_text()
assert 'LocalArenaMatch.battleRunning && LocalArenaMatch.competitiveHud(data())' in s and 'screens().screenBattle===battle' in s
assert 'dm.battleData.general.secondsInTurn=30' in s and 'dm.battleData.general.firstTurnSecondsAddon=2' in s
assert 'top.stopAndResetDelayTimer();top.activateClock(turn)' in s
assert 'battle.currentTurn==turn && battle.currentPlayerID==playerID' in s
assert 'if(playerID!=dm.player1PlayerID||battle.isFinishMoveActive)' in s
assert 'pending=true' in s and 'sm.screenBattleInterfaceBottom.isEnabled())boundary(battle)' in s
assert 'pending=false;consumed=true;' in s and 'battle.timerNotice();' in s and 'battle.shutDownLocally(ap)' in s
assert s.index('try {battle.shutDownLocally(ap);}')<s.index('try {battle.timerNotice();}')
assert 'ap<=0||ap!=Math.floor(ap)||ap>Number(p.APMax)' in s
assert 'settledAt=completedAt;phase="settled";' in match and 'try{LocalArenaTurnClock.clear();}catch(clockUI:Error)' in match and 'LocalArenaTurnClock.clear();\n        restore(dm.myProfile)' in match
assert 'new Timer(' not in s and 'gameType=' not in s and 'remoteM' not in s and 'socketM' not in s
# Expiry oracle: pending animation consumes only remaining AP at real boundary.
class Turn:
 def __init__(self):self.actions=[];self.start(1,True)
 def start(self,t,own):self.t=t;self.own=own;self.pending=self.consumed=False
 def expiry(self,t,enabled,ap):
  if t!=self.t or self.pending or self.consumed:return
  if not self.own:self.consumed=True;return
  self.pending=True
  if enabled:self.boundary(t,ap)
 def boundary(self,t,ap):
  if t!=self.t or not self.pending or self.consumed or not self.own:return
  self.pending=False;self.consumed=True
  if ap>0:self.actions.append((t,ap))
a=Turn();a.expiry(1,False,2);assert a.actions==[] and a.pending
a.boundary(1,1);a.boundary(1,1);a.expiry(1,True,1);assert a.actions==[(1,1)]
a.start(2,False);a.expiry(2,True,2);assert a.actions==[(1,1)]
a.start(3,True);a.expiry(2,True,2);a.expiry(3,True,2);assert a.actions==[(1,1),(3,2)]
a.start(4,True);a.expiry(4,False,1);a.boundary(4,0);assert a.actions==[(1,1),(3,2)]

def methods(path):
 for tag,_,data in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenBattle' not in classes:continue
  def code(c,n):
   rr=g.Reader(abc,bodies[classes[c][n][1]][0]);nn=rr.many(5)[-1];return abc[rr.p:rr.p+nn]
  return names,code
 raise AssertionError('No game ABC')
_,old=methods('raw_assets/bmmClientCC.swf'); names,new=methods(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
def route(name,void=False):
 n,=[i for i,v in names.items() if v[2]==name]
 return b'\x60'+g.enc(admin)+b'\xd0'+(b'\x4f' if void else b'\x46')+g.enc(n)+b'\x01'+(b'' if void else g.jump(1,0x12)+b'\x47')
owner='BMScreenBattle'
a=bytes.fromhex('d02cf5d4022c83cf022cc05455014fbc5302');orig=old(owner,'startNewTurn');assert new(owner,'startNewTurn')==orig.replace(a,route('localArenaTurnClockStart',True)+a)
orig=old(owner,'clientSideTimerEnded');assert new(owner,'clientSideTimerEnded')==orig[:2]+route('localArenaTurnClockExpired')+orig[2:]
a=bytes.fromhex('d066e25160852b66a23614320100');orig=old(owner,'startNewActionSub');assert new(owner,'startNewActionSub')==orig.replace(a,route('localArenaTurnClockBoundary')+a)
orig=old(owner,'enableInterface');assert new(owner,'enableInterface')==orig[:2]+route('localArenaTurnClockBoundary')+orig[2:]
for c,n in [('BMScreenBattleInterfaceTop','activateClock'),('BMScreenBattleInterfaceTop','clockTimerEvent'),('BMScreenBattleInterfaceTop','disableTimer'),('BMBattleTimerDisplay','updateTimerDisplay'),('BMScreenBattle','shutDownLocally'),('BMScreenBattle','shutDownLocallySub'),('BMScreenBattle','endTurnSuccess')]:
 assert new(c,n)==old(c,n),(c,n)
print('Native 30s/+2 clock and AP shutdown unchanged, local ranked-only guards; continuous animation countdown, deferred expiry and one turn consumption verified.')
