from pathlib import Path
league=Path('scripts/LocalArenaLeague.as').read_text()
assert 'screen.txtCountdown.text=""' in league and 'getLadderRankByProgress' in league
assert 'screen.txtTitle.text="LOCAL LEAGUE"' not in league and 'nick:"BOT: "+name' in league
assert 'var fresh:Boolean=!s.rivals||!s.rivals.rows;' in league and 'ensure(s);if(fresh)return;' in league
assert 'if(prior)for(var old:String in prior)rows[old]=prior[old]' in league
assert 'return match&&NAMES.indexOf(match[1])>=0?String(match[1]):null;' in league
match=Path('scripts/LocalArenaMatch.as').read_text()
assert 'LocalArenaLeague.record(state,botName,won);' in match
panel=Path('scripts/LocalArenaGhostPanel.as').read_text()
assert 'savedCodes()' in panel and 'LocalArenaGhost.validate(data(),String(rows[idx]))' in panel
assert 'LocalArenaGhost.exportMech(data(),exportMechNo,nick.text)' in panel
assert 'Always validate the current text' in panel and 'state.ghosts=before' in panel
print('Local simulated rival records and saved ghost picker remain local, native item validation retained.')

assert "identity(LocalArenaGhost.validate(dm,String(rows[i])))==key" in panel and "parts.sort();" in panel and "normalizeSaved(before,dm)" in panel

recovery=Path("scripts/LocalBattleRecovery.as").read_text()
assert "now-since>=60000" in recovery and "b.releaseFromError()" in recovery and "event.stopImmediatePropagation()" in recovery and "LocalArenaMatch.battleRunning" in recovery
assert "LocalBattleRecovery.start()" in match and "LocalBattleRecovery.stop()" in match
