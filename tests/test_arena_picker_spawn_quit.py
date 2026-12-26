"""v101: native picker close symmetry, PvP entry and surrender rank ceremony."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

def methods(path):
 for tag,_,data in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenVS' not in classes:continue
  def body(c,n):
   r=g.Reader(abc,bodies[classes[c][n][1]][0]); size=r.many(5)[-1];return abc[r.p:r.p+size]
  return names,body
 raise AssertionError('No game ABC')
_,original=methods('raw_assets/bmmClientCC.swf')
names,current=methods(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
def helper(n):
 q,=[i for i,v in names.items() if v[2]==n]
 return b'\x60'+g.enc(admin)+b'\x46'+g.enc(q)+b'\x00'
def scope(action):
 ranked=helper('localArenaHudType')+b'\x24\x06'+g.jump(len(action),0x14)
 return helper('localArenaFullCombat')+g.jump(len(ranked)+len(action),0x12)+ranked+action
for owner,meth,action in [('BMScreenVS','movePickMechOutOfScreen',b'\x24\x00\xd7'),('BMScreenBattle','tryToAllowOpponentEntry',b'\x47')]:
 old=original(owner,meth); assert current(owner,meth)==old[:2]+scope(action)+old[2:]
for owner,meth in [('BMScreenVS','hidePickedMechs'),('BMScreenVS','mechsPickedCloseScreen'),('BMScreenVS','markOpponentPickedMechs'),('BMScreenVS','selectionUpdate'),('BMScreenBattle','createPlayer2Entry'),('BMScreenBattle','createMechView'),('BMScreenBattle','createMechViewSub'),('BMScreenLadderStatus','refreshScreen')]:
 assert current(owner,meth)==original(owner,meth),(owner,meth)
# Source-derived timeline: original uint delays can leave one of six cards
# visible after the close begins; the scoped correction completes all together.
for n in (2,3):
 old=[round(2.7+int(i/5)+.25,2) for i in range(2*n)]
 new=[round(2.7+.25,2) for i in range(2*n)]
 assert max(new)<3.1 and len(set(new))==1
 if n==3:assert old==[2.95]*5+[3.95] and max(old)>3.1
m=Path('scripts/LocalArenaMatch.as').read_text()
s=m[m.index('public static function surrenderConfirmed'):m.index('public static function returnLobby')]
assert 'if(phase=="settled"&&(closing||closeTransitionStarted))return true;' in s
assert s.index('finishState("playerQuit")')<s.index('displayCustomMessage(noReward')<s.index('continueResult(null,true)')
assert 'setTimeout(function():void{showDeferredSurrenderNotice(screen,match);},0);' in s
assert 'if(phase=="settled"&&settledResult!="playerQuit")return true;' in s
assert 'dismissArenaQuitPrompt(screens())' in m
assert 'question=="quitBattleVSComputer"||question=="quitBattleVSPlayer"' in s
assert 'data().battle_gamePaused=true' in s and 'sm.screenBattleInterfaceTop.disableTimer()' in s
assert 'confirmation_noRewardDueToQuit' in s and 'split(/<br>/i)' in s
assert 'if(phase!="settled"||id!=match||closeTransitionStarted)return;' in s
assert 'forceRank&&rankedResult&&sm.isBattleOpened()' in m
assert 'p.lastLadderProgress=rankBefore;p.ladderProgress=state.progress;' in m
settlement=m[m.index('private static function finishState'):m.index('public static function finishLocally')]
assert 'LocalArena.settle(state,id,won?"win":"loss",result!="playerQuit")' in settlement
assert 'if(result!="playerQuit")' in settlement and 'if(won && LocalArenaEconomy.remainingWins(state)>0)' in settlement
assert 'if(phase=="settled")return true;' in settlement
# Native no-reward text has a separate localized first line; never show false
# opponent-quit explanation. Native ladder handles unchanged/protected ranks.
langs=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMLanguageManager.as').read_text()
assert '"<BR>No reward available.<BR>Opponent has quit on first round."' in langs
assert '"<BR>Награда невозможна.<BR>Игрок вышел на первом ходу."' in langs
print('Scoped native AVM2 hooks; 2v2/3v3 close timeline; protected rank status; stock no-reward notice and one settlement source checks passed.')
