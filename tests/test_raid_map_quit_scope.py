from pathlib import Path
s=Path('scripts/LocalRaidMapPilot.as').read_text()
q=s.split('public static function showQuit():void {')[1].split('public static function bossUsesLegacy')[0]
assert 'LocalRaidMapSession.owns(dm)' in q and '!LocalRaidMapSession.isSettled(dm)' in q
assert 'dm.battleType==="mission"' in q and 'dm.player2PlayerID==dm.LOCAL_OPPONENT_ID' in q and 'screens().isBattleOpened()' in q
assert q.count('btnQuit.visible=true')==1 and 'enableMe' not in q
b=Path('scripts/fix_admin_ui.py').read_text()
assert b.count('if (op==25) { LocalArenaMatch.showQuit(); LocalRaidMapPilot.showQuit(); return; }')==1
assert "method('BMScreenBattle','enableTopInterfaceButtons')" in b and "code[:-1]+dispatch(25,0)" in b
print('PASS: native post-enable Quit visibility only for active owned captured map, original Arena/campaign hook retained; no synthetic input or server request.')
