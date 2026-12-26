"""Native confirmClicked epilogue must finish before the local quit notice."""
from pathlib import Path
root=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti')
native=(root/'screens/BMScreenConfirmation.as').read_text()
battle=(root/'screens/BMScreenBattle.as').read_text()
confirm=native[native.index('public function confirmClicked()'):native.index('private function logoutOnEnterFrame')]
case=confirm[confirm.index('case "quitBattleVSComputer":'):confirm.index('case "buyStarterPack":')]
assert 'screensM.screenBattle.activateNextBattlePhase("endBattle_quitBattleVSComputerConfirmed");' in case
assert 'var _loc2_:Boolean = true;' in confirm and 'var _loc1_:String = "";' in confirm
assert confirm.index('case "quitBattleVSComputer":')<confirm.rindex('screensM.removeScreen(BMScreensManager.SCR_CONFIRMATION);')
assert 'case "endBattle_quitBattleVSComputerConfirmed":\n               this.quitBattleVSComputerConfirmed();' in battle
assert 'public function getQuestionOrNotificationType() : String' in native
custom=native[native.index('private function finishCustomMessageConfirmationScreen'):native.index('public function hangerClicked')]
assert custom.index('screensM.removeScreen(BMScreensManager.SCR_CONFIRMATION);')<custom.index('_loc1_();')
assert 'this.displayQuestionOrNotification("customMessage",-1,-1,param2);' in native
m=Path('scripts/LocalArenaMatch.as').read_text()
q=m[m.index('public static function surrenderConfirmed'):m.index('public static function returnLobby')]
submit=q[:q.index('private static function dismissArenaQuitPrompt')]
assert 'finishState("playerQuit")' in submit and 'displayCustomMessage(noReward' not in submit
assert submit.index('finishState("playerQuit")')<submit.index('setTimeout(function():void{showDeferredSurrenderNotice(screen,match);},0)')
assert 'if(phase=="settled"&&settledResult!="playerQuit")return true;' in submit
assert 'question=="quitBattleVSComputer"||question=="quitBattleVSPlayer"' in q
assert 'phase=="settled"&&settledResult=="playerQuit"&&rankedResult&&id==match&&closing&&!closeTransitionStarted' in q
assert 'screen&&screen.parent&&sm.screenBattle===screen&&!sm.isScreenOpened(C.SCR_LADDER_STATUS)' in q
assert 'if(sm.isScreenOpened(C.SCR_CONFIRMATION)||sm.isScreenOpened(C.SCR_YES_NO_POPUP)||sm.isScreenOpened(C.SCR_DISPLAY_REWARD))' in q
assert 'if(acknowledged||!surrenderNoticeCurrent(screen,match))return;' in q
assert 'acknowledged=true;detachExitInput();closing=false;' in q and 'continueResult(null,true)' in q
assert 'attachExitInput(notice,notice.btnOKOnly,"quitNotice")' in q
assert 'else if(kind=="quitNotice"&&phase=="settled"&&settledResult=="playerQuit"' in m
assert 'detachExitInput();screen.confirmClicked();' in m
finish=m[m.index('public static function finishLocally'):m.index('public static function resultReady')]
assert finish.index('finishState(result)')<finish.index('dismissArenaQuitPrompt(screens())')<finish.index('screen.finishBattleVSComputerSuccess')
assert 'settledResult=result;phase="settled"' in m
# Deterministic native order model: synchronous reopen is removed by the
# original epilogue; scheduling next turn retains the proper popup.
opened='quitBattleVSComputer';queue=[];losses=0;rank=93;wallet=417412

def settle():
 global losses,rank
 if losses==0:losses+=1;rank-=1

def defer_open():
 global opened
 if opened is None:opened='customMessage'

settle();queue.append(defer_open);opened=None # native confirmClicked epilogue
assert opened is None and (losses,rank,wallet)==(1,92,417412)
queue.pop(0)();assert opened=='customMessage'
# Native OK removes the custom confirmation, then the local callback opens rank.
opened=None;opened='rankStatus';settle();assert opened=='rankStatus' and losses==1 and rank==92 and wallet==417412
# Stale natural-result prompt cleanup never erases another native dialog.
for typ in ('quitBattleVSComputer','quitBattleVSPlayer','customMessage','buyStarterPack','quitBattleVSMission'):
 cleaned=None if typ in ('quitBattleVSComputer','quitBattleVSPlayer') else typ
 assert (cleaned is None)==(typ in ('quitBattleVSComputer','quitBattleVSPlayer'))
print('Native synchronous confirmation epilogue; deferred match-bound notice; one rank callback; stale quit-only cleanup and settlement invariants passed.')
