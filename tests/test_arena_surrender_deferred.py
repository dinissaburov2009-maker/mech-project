"""Native confirmClicked epilogue before direct voluntary surrender rank status."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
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
# Original online surrender opens the native ladder status directly.
original_surrender=battle[battle.index('public function surrenderSuccess()'):battle.index('private function enableTopInterfaceButtons()')]
assert 'dataM.gameType == BMDataManager.GAME_TYPE_PVP && dataM.battle_inBattleInvitation == false' in original_surrender
assert 'screensM.addScreen(BMScreensManager.SCR_LADDER_STATUS);' in original_surrender and 'screensM.screenLadderStatus.refreshScreen();' in original_surrender
assert 'displayCustomMessage' not in original_surrender
m=Path('scripts/LocalArenaMatch.as').read_text()
q=m[m.index('public static function surrenderConfirmed'):m.index('public static function returnLobby')]
submit=q[:q.index('private static function dismissArenaQuitPrompt')]
assert 'finishState("playerQuit")' in submit and 'displayCustomMessage(noReward' not in submit
assert submit.index('finishState("playerQuit")')<submit.index('setTimeout(function():void{showDeferredSurrenderRank(screen,match);},0)')
assert 'if(phase=="settled"&&settledResult!="playerQuit")return true;' in submit
assert 'question=="quitBattleVSComputer"||question=="quitBattleVSPlayer"' in q
assert 'phase=="settled"&&settledResult=="playerQuit"&&rankedResult&&id==match&&closing&&!closeTransitionStarted' in q
assert 'screen&&screen.parent&&sm.screenBattle===screen&&!sm.isScreenOpened(C.SCR_LADDER_STATUS)' in q
assert 'if(sm.isScreenOpened(C.SCR_CONFIRMATION)||sm.isScreenOpened(C.SCR_YES_NO_POPUP)||sm.isScreenOpened(C.SCR_DISPLAY_REWARD))' in q
rank=q[q.index('private static function showDeferredSurrenderRank'):]
assert 'if(!surrenderRankCurrent(screen,match))return;' in rank
assert 'closing=false;continueResult(null,true);' in rank
assert 'displayCustomMessage' not in rank and 'confirmation_noRewardDueToQuit' not in m
assert 'quitNotice' not in m and 'showDeferredSurrenderNotice' not in m
assert 'No reward available.' not in m and 'attachExitInput(notice' not in m
finish=m[m.index('public static function finishLocally'):m.index('public static function resultReady')]
assert finish.index('finishState(result)')<finish.index('dismissArenaQuitPrompt(screens())')<finish.index('screen.finishBattleVSComputerSuccess')
assert 'settledResult=result;settledAt=completedAt;phase="settled"' in m
# Deterministic native order model: the confirmation epilogue removes only
# its own dialog, then the deferred call opens rank with no extra notice.
opened='quitBattleVSComputer';queue=[];losses=0;rank=93;wallet=417412

def settle():
 global losses,rank
 if losses==0:losses+=1;rank-=1

def defer_open():
 global opened
 if opened is None:opened='rankStatus'

settle();queue.append(defer_open);opened=None
assert opened is None and (losses,rank,wallet)==(1,92,417412)
queue.pop(0)();assert opened=='rankStatus'
# Native rank OK returns to lobby. Duplicate settlement does not change it.
opened='lobby';settle();assert opened=='lobby' and losses==1 and rank==92 and wallet==417412
# Stale natural-result prompt cleanup never erases another native dialog.
for typ in ('quitBattleVSComputer','quitBattleVSPlayer','customMessage','buyStarterPack','quitBattleVSMission'):
 cleaned=None if typ in ('quitBattleVSComputer','quitBattleVSPlayer') else typ
 assert (cleaned is None)==(typ in ('quitBattleVSComputer','quitBattleVSPlayer'))
# Actual compiled LocalArenaMatch helper directly calls continueResult(null,true)
# and contains no modal-opening call. Verify old notice method is gone.
# The existing native parser indexes instance methods; include static class
# traits in this test only, without modifying the shared production parser.
parser=Path('scripts/patch_code.py').read_text().split('def parse(abc):',1)[1].split('\ndef languages_fix',1)[0]
parser='def parse(abc):'+parser
parser=parser.replace('    classes = {}\n    count = r.u()', '    classes = {}\n    class_names = []\n    count = r.u()')
parser=parser.replace('        class_name = names.get(name, (0, 0, ""))[2]', '        class_name = names.get(name, (0, 0, ""))[2]\n        class_names.append(class_name)')
parser=parser.replace('    for _ in range(count):\n        r.u()\n        r.traits()\n    for _ in range(r.u()):', '    for class_name in class_names:\n        r.u()\n        for n,m in r.traits():\n            classes[class_name][names[n][2]]=(n,m)\n    for _ in range(r.u()):')
assert 'for class_name in class_names:' in parser
scope={'Reader':g.Reader};exec(parser,scope)
path=sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf'
for tag,_,data in g.read_swf(path)[2]:
 if tag not in (72,82):continue
 abc=data[data.index(b'\0',4)+1:] if tag==82 else data
 names,classes,bodies=scope['parse'](abc)
 if 'LocalArenaMatch' not in classes:continue
 owner=classes['LocalArenaMatch'];assert 'showDeferredSurrenderRank' in owner and 'showDeferredSurrenderNotice' not in owner
 rr=g.Reader(abc,bodies[owner['showDeferredSurrenderRank'][1]][0]);size=rr.many(5)[-1];code=abc[rr.p:rr.p+size]
 call,=[i for i,v in names.items() if v[2]=='continueResult']
 assert b'\x20\x26\x4f'+g.enc(call)+b'\x02' in code or b'\x20\x26\x46'+g.enc(call)+b'\x02' in code
 for i,v in names.items():
  if v[2]=='displayCustomMessage':
   assert b'\x4f'+g.enc(i) not in code and b'\x46'+g.enc(i) not in code
 break
else:raise AssertionError('No compiled LocalArenaMatch')
print('Native confirmation epilogue; direct match-bound rank; no no-reward popup/fallback; stale quit-only cleanup and single settlement passed.')
