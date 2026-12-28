"""Offline-only local arena prototype: native UI hooks and state/ghost safeguards."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
 initial=json.loads(z.read('original_capture_clean.json'))['initial']
ranks=initial['general']['rankPerLadderProgressList']
assert len(ranks)==126 and ranks[1]==25 and ranks[-1]==1
state=Path('scripts/LocalArena.as').read_text()
assert 's.pending!=id' in state and 'Math.min(125,before+(streak>=3?2:1))' in state and 'Math.max(1,before-1)' in state
assert 'if(rank>=20)return before;' in state and 'if(rank<=5&&format!=2)return Math.max(dm.getLadderProgressBaseByRank(5),before-1);' in state
assert 'LocalArenaLeague.refreshPopulationLobby(screen,dm,state,true)' in state and 'dm.guestSharedObject.data' in state
assert 'stockText("multiplayerLadder_seasonEndsIn")' in state
match=Path('scripts/LocalArenaMatch.as').read_text()
assert 'dm.gameType!=1 && dm.gameType!=2' in match
assert 'pid==dm.LOCAL_OPPONENT_ID' in match and 'mech>=1 && mech<=teamCount' in match and 'dm.player1PlayerID!=dm.LOCAL_PLAYER_ID' in match
assert 'dm.startBattleVSComputer("regular","mech"' in match and 'screen.finishBattleVSComputerSuccess(0,0,0,0' in match
assert 'restore(dm.myProfile)' in match and 'lobby_searchForBattle' not in match
assert 'LocalArenaMatch.prepareOpponent(dm,id,mech)' in Path('scripts/fix_admin_ui.py').read_text()
assert 'LocalArena.settle(state,id,\"cancel\")' in match and 'ghostHistory' in match
assert 'screen.btnChatRoom.text=stockText("multiplayerLadder_chat")' in state and 'screen.btnLeague.visible=true;' in state
assert 'screen.btnLeague.text="LEAGUE"' not in state and 'screen.btnShop.text="SHOP"' not in state
assert 'LocalArenaGhostPanel.install(screen)' not in state and 'screen.createWinningWallMobileBitmap()' in state
assert 'generalLibraryExtensionLoaded?1+int(id%8):1+int(id%2)' in match
ghost=Path('scripts/LocalArenaGhost.as').read_text()
assert 'format:"MECH-GHOST-1",nick:nick,parts:parts' in ghost and 'OfflineCatalog.imported(id)' in ghost and 'OfflineCatalog.nativeItem(id)' in ghost
assert 'weight>dm.weightMax' in ghost and 'seen[p.slot]' in ghost
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMDataManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 def code(cls,method):
  r=g.Reader(abc,bodies[classes[cls][method][1]][0]);n=r.many(5)[-1];return abc[r.p:r.p+n]
 assert code('BMScreenTransitionsManager','multiplayerLadderClicked')==bytes.fromhex('d030d02768d17fd0d168c27fd02768c37fd02cc5d9024fd67f0147')
 assert code('BMScreenMultiPlayerLadder','refreshSpecialOffers')==b'\xd0\x30\x47'
 for cls,method,op in [('BMScreenMultiPlayerLadder','refreshScreen',22),('BMScreenMultiPlayerLadder','searchForBattleClicked',23),('BMScreenMultiPlayerLadder','leagueClicked',35),('BMScreenBattle','enableTopInterfaceButtons',25)]:
  assert b'\x60'+g.enc(admin)+b'\x24'+bytes([op])+b'\xd0\x4f'+g.enc(admin+2)+b'\x02' in code(cls,method)
 q,=[i for i,v in names.items() if v[2]=='localArenaSurrenderConfirmed']
 assert code('BMScreenBattle','surrenderSuccess').startswith(b'\xd0\x30\x60'+g.enc(admin)+b'\xd0\x46'+g.enc(q)+b'\x01\x12\x01\x00\x00\x47')
 assert b'\x60'+g.enc(admin)+b'\x24\x18\xd0\xd1\x4f'+g.enc(admin+2)+b'\x03' in code('BMDataManager','createPlayerData')
 assert names[10553][2]=='_battleReport' and b'\xd0\x66'+g.enc(10553)+b'\x46'+g.enc(admin+9)+b'\x03' in code('BMScreenBattle','finishBattleVSComputerLocally')
 assert b'\x46'+g.enc(admin+10)+b'\x01' in code('BMDataManager','battle_afterBattleFunctions')
 assert b'\x46'+g.enc(admin+11)+b'\x01' in code('BMScreenBattleResult','doContinue')
 assert code('BMExternalAssetsManager','shouldLoadGeneralLibraryExtensionAfterInit')==bytes.fromhex('d0302748')
 break
else:raise AssertionError('No game ABC')
print('Local Arena original rank table, guest-only native combat/result dispatch and ghost validation verified.')

# Native VS search route and cancellation guard preserve the original non-local
# path but never call lobby sockets for a local reserved match.
assert 'sm.addScreen(C.SCR_VS,true,null,[true])' in match
assert 'if(raidPractice){\n                searching(screen);\n                timer=setTimeout(start,1800+int(Math.random()*1200));\n            }else openNativeSearch(screen);' in match
assert 'if(raidPractice)sm.addScreen(C.SCR_VS,true,null,[false]);' in match
assert 'if(raidPractice)sm.screenVS.activateScreen();' in match
assert 'cancelSearch(false)' in match and 'if(phase!="search")return 2' in match
assert 'if(id!=matchID||phase!="starting")return;' in match
assert 'searchVS=sm.screenVS' in match and 'sm.screenMultiPlayerLadder.removeMe()' in match
assert 'mech.initialize(-1,0)' in match and 'return itemStructure(parts)' in match
assert 'row.mcReward1.setIconByType(high?"arenaCoins":"gold")' in state
assert 'screen.btnSearchForBattle_withMechsPerBattle.y+=34' in state
assert '"btnSearchForBattle","btn1V1","btn2V2","btn3V3"' in state
assert 'screen.btnReplays.enableMe()' in state
assert [names[admin+i][2] for i in (22,23,24)]==['localArenaVSPreview','localArenaVSCancel','localArenaVSTip']
vs=code('BMScreenVS','createFakeMech')
assert b'\x60'+g.enc(admin)+bytes.fromhex('60852bd3620446')+g.enc(admin+22)+b'\x03' in vs
cancel=code('BMScreenVS','cancelClicked')
assert b'\x60'+g.enc(admin)+b'\xd0\x46'+g.enc(admin+23)+b'\x01' in cancel
assert b'\xd0\x26\x68'+g.enc(15193)+b'\xd0\x4f'+g.enc(12247)+b'\x00\x47' in cancel
assert cancel.endswith(bytes.fromhex('d066e97612090000d066f1594fe21b0047d02668d97660832b66db3f4fef3f00d066f1594fe21b005dbc24d066c57666d6be015d932b2ca4e70246932b014fbc240247'))
assert code('BMScreenVS','refreshTip')==bytes.fromhex('d030d060852b66ee3546e70b004f9b7701d066e55bd066d57661d902d066e55b66dea401240114110000d066e55bd066e55b66d902240aa061d90247')
assert b'\xd0\x4f'+g.enc(12284)+b'\x00' in code('BMScreenMultiPlayerLadder','refreshScreen')
tick=b'\x60'+g.enc(admin)+b'\x24\x5c\xd0\x4f'+g.enc(admin+2)+b'\x02'
assert code('BMScreenMultiPlayerLadder','onEnterFrameTrigger')==bytes.fromhex('d030609a96012013')+(8+len(tick)).to_bytes(3,'little',signed=True)+bytes.fromhex('d066915f4f830500')+tick+b'\x47'
print('Native VS shadow search, offline-only cancel guard, native reward row and rank animation verified.')

# Exact authored reward-only view: omit unearned MIX bonus and baked plus,
# preserve native coin/counter and visibly disable unavailable Replay.
assert 'Math.abs(child.x-158.15)<0.1' in state and 'Math.abs(child.y-50.65)<0.1' in state
assert 'bonus.visible=high' in state and 'cover.graphics.beginFill(0x0C2D42)' in state
assert 'cover.graphics.drawRect(98,22,28,38)' in state
assert 'screen.btnReplays.alpha=1;screen.btnReplays.mouseEnabled=true' in state
assert 'vs.btnCancel.buttonCore.isButtonEnabled()' in match
assert 'timer=setTimeout(start,SEARCH_MIN_MS+int(Math.random()*SEARCH_RANGE_MS))' in match
assert 'SEARCH_MIN_MS:uint=8000' in match and 'SEARCH_RANGE_MS:uint=4000' in match
assert 'clearTimeout(openWatchdog);openWatchdog=0' in match
assert b'\x60'+g.enc(admin)+b'\x24\x30\xd0\x4f'+g.enc(admin+2)+b'\x02' in code('BMScreenVS','openScreenAnimationsDone')
print('Native search timer begins only after visible open; MIX/plus only for earned daily win eligibility, Replay opens only validated local recordings.')

# Only the already-settled local ranked match displays local currency via the
# native coin prize. Campaign/Raid/ghost result paths keep original arguments.
assert 'get rankedResult():Boolean { return phase=="settled" && ranked && !raidPractice && !transitionPractice; }' in match
assert 'screen.finishBattleVSComputerSuccess(0,0,0,0' in match
assert 'r.mcSubTitle.text=LocalArena.stockText("battleResult_battleRewards")' in match
assert names[admin+25][2]=='localArenaResultIsRanked'
earned,=[i for i,v in names.items() if v[2]=='localArenaEarnedPrizes']
assert b'\x60'+g.enc(admin)+b'\xd0\x46'+g.enc(earned)+b'\x01\x12' in code('BMScreenBattleResult','setPrizes')
assert b'\x60'+g.enc(admin)+b'\x24\x31\xd0\x4f'+g.enc(admin+2)+b'\x02' in code('BMScreenBattleResult','refreshScreen')
print('Ranked-only native earned reward presentation; no duplicate currency award.')

# Direct mobile Back fallback is installed only for the active local VS.
# Mouse/Touch coordinates use the actual native hit area, no global routing
# patch and no click swallowed unless the native Back button was hit.
assert 'attachSearchInput(searchVS)' in match and 'searchInputArea.hitTestPoint(x,y,false)' in match
assert 'vs.btnCancel.mouseHitArea as DisplayObject' in match and 'searchInputStage=vs.stage as Stage' in match
assert 'if(phase!="search"||raidPractice||!timer' in match and 'b.buttonCore.isButtonEnabled()' in match
assert 'e.stopImmediatePropagation();cancelFromInput()' in match and 'searchVS.cancelClicked()' in match
assert 'searchInputStage.removeEventListener(MouseEvent.CLICK,onSearchClick,capture)' in match
assert 'searchInputStage.removeEventListener(TouchEvent.TOUCH_TAP,onSearchTouchTap,capture)' in match
assert 'private static function cancelSearch(removeVS:Boolean=true):void {\n        detachSearchInput();' in match
assert 'private static function start():void {\n        detachSearchInput();' in match
assert 'LAB_CANCEL_DIAGNOSTIC:Boolean=false' in match
print('Local-only direct native Back hit-test, cleanup, duplicate guard and production visible delay verified.')

assert 'stockText("multiplayerChat_winningWallMessage")' in state
assert 'screen.addWinningWallMessage(history)' in state and 'LOCAL LEAGUE  •' not in state
assert 'OFFLINE ARENA • Searching for a local bot' not in match
assert 'LOCAL ARENA • Rank ' not in match
admin_ui=Path('scripts/AdminErrors.as').read_text()
assert 'diagnosticInfo=info' in admin_ui and 'ADMIN_BUILD:String="v__BUILD__"' in admin_ui
assert 'diag=label' not in admin_ui and 'st.addChild(toast)' in admin_ui
print('Original localized Arena/VS/result text, actual local winning wall, diagnostics now settings-only.')
