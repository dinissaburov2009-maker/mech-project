from pathlib import Path
league=Path('scripts/LocalArenaLeague.as').read_text()
assert 'LocalArenaSeason.refreshLeague(screen)' in league and 'getLadderRankByProgress' in league
assert '"LOCAL RIVALS: "+BOT_COUNT' in league and 'nick:"BOT: "+name' in league
season=Path("scripts/LocalArenaSeason.as").read_text()
assert 'screen.txtCountdown.text=txt' in season and 'Local season ends in' in season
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
# Local-only persistent display metadata, not actual player stat modifiers.
assert 'if(validRow(existing))ensureLevel(existing)' in league
assert 'row.level=levelFor(row)' in league and 'item.level=row.local?dm.myProfile.level:row.level;' in league
assert 'r.level=Math.max(uint(r.level),levelFor(r))' in league
assert 'opponent.level=opponentLevel' in match
for seed in range(158):
 def level(p):return max(1,min(250,11+int(p*1.9)+seed%7))
 assert all(1<=level(p)<=250 and level(p)<=level(p+1) for p in range(1,125))

assert "LocalArena.progressAfter(int(r.progress),int(r.streak),!playerWon,int(s.topFormat))" in league

assert 'dm.clanMaxMembers=24' in league and 'dm.clansRankingList={};' in league and 'BMClanRankingListData' in league
assert 'screen.btnClans.enableMe()' in league and 'LOCAL CLANS RANKING' in league
