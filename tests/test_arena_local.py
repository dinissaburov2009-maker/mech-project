"""Offline-only local arena prototype: native UI hooks and state/ghost safeguards."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
 initial=json.loads(z.read('original_capture_clean.json'))['initial']
ranks=initial['general']['rankPerLadderProgressList']
assert len(ranks)==126 and ranks[1]==25 and ranks[-1]==1
state=Path('scripts/LocalArena.as').read_text()
assert 's.pending!=id' in state and 'Math.min(125,s.progress+1)' in state and 'Math.max(1,s.progress-1)' in state
assert 'OFFLINE ARENA' in state and 'dm.guestSharedObject.data' in state
match=Path('scripts/LocalArenaMatch.as').read_text()
assert 'dm.gameType!=1 && dm.gameType!=2' in match
assert 'pid==dm.LOCAL_OPPONENT_ID' in match and 'mech==1' in match and 'dm.player1PlayerID!=dm.LOCAL_PLAYER_ID' in match
assert 'dm.startBattleVSComputer("regular","mech"' in match and 'screen.finishBattleVSComputerSuccess(0,0,0,0' in match
assert 'restore(dm.myProfile)' in match and 'lobby_searchForBattle' not in match
assert 'LocalArenaMatch.prepareOpponent(dm,id,mech)' in Path('scripts/fix_admin_ui.py').read_text()
assert 'LocalArena.settle(state,id,\"cancel\")' in match and 'ghostHistory' in match
assert 'screen.btnChatRoom.text="FRIENDS"' in state and 'screen.btnLeague.text="LEAGUE"' in state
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
 assert code('BMScreenTransitionsManager','multiplayerLadderClicked').endswith(b'\xd0\x4f'+g.enc(16358)+b'\x00\x47')
 assert code('BMScreenMultiPlayerLadder','refreshSpecialOffers')==b'\xd0\x30\x47'
 for cls,method,op in [('BMScreenMultiPlayerLadder','refreshScreen',22),('BMScreenMultiPlayerLadder','searchForBattleClicked',23),('BMScreenMultiPlayerLadder','chatRoomClicked',34),('BMScreenMultiPlayerLadder','leagueClicked',35),('BMScreenBattle','enableTopInterfaceButtons',25),('BMScreenBattle','surrenderSuccess',26)]:
  assert b'\x60'+g.enc(admin)+b'\x24'+bytes([op])+b'\xd0\x4f'+g.enc(admin+2)+b'\x02' in code(cls,method)
 assert b'\x60'+g.enc(admin)+b'\x24\x18\xd0\xd1\x4f'+g.enc(admin+2)+b'\x03' in code('BMDataManager','createPlayerData')
 assert b'\x46'+g.enc(admin+9)+b'\x02' in code('BMScreenBattle','finishBattleVSComputerLocally')
 assert b'\x46'+g.enc(admin+10)+b'\x01' in code('BMDataManager','battle_afterBattleFunctions')
 assert b'\x46'+g.enc(admin+11)+b'\x01' in code('BMScreenBattleResult','doContinue')
 assert code('BMExternalAssetsManager','shouldLoadGeneralLibraryExtensionAfterInit')==bytes.fromhex('d0302748')
 break
else:raise AssertionError('No game ABC')
print('Local Arena original rank table, guest-only native combat/result dispatch and ghost validation verified.')
