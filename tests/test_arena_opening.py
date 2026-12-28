"""Native opening proof, localized scope and deterministic replay metadata.
No Android/AVM2 runtime asserted."""
from pathlib import Path
import re,sys
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
source=lambda name:Path('scripts/'+name+'.as').read_text()
match=source('LocalArenaMatch');arena=source('LocalArena');replay=source('LocalArenaReplay');season=source('LocalArenaSeason')
native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti')
assert 'In multiplayer battles the player with the higher rank starts second.' in (native/'managers/BMLanguageManager.as').read_text()
assert 'this.battleData.startingPlayer = 1;' in (native/'managers/BMDataManager.as').read_text()
assert match.count('LocalArena.stageOpening(')==1
assert match.index('id=LocalArena.reserve(state)')<match.index('LocalArena.stageOpening(state,id')<match.index('phase="search";status="arena searching')
assert 'ownRank==rivalRank?Math.random():0' in match
assert 'if(!startingSide)throw Error("Ranked opening reservation unavailable");' in match
assert match.index('dm.battleData.startingPlayer=startingSide')<match.index('restore(dm.myProfile);phase=teamCount>1?')
assert match.index('dm.battleData.startingPlayer=startingSide')<match.index('sm.addBattleScreens();')
assert 'ranked&&!transitionPractice&&!raidPractice' in match
assert 'return replayOpeningPlayer()!=0&&fullCombat(dm);' in match
assert 'if(s.hasOwnProperty("pendingOpening"))return openingFor(s,id)' in arena
assert 'historyRow.startingPlayer=starter' in arena
assert 'record={startingPlayer:starter' in replay
assert 'dm.battleData.startingPlayer!=starter' in replay
assert replay.count('matchingOpening(h,h.replay)')==2
assert 'matchingOpening(history[history.length-1],r)' in replay
assert 'playbackStarter=h.replay.hasOwnProperty("startingPlayer")?int(h.replay.startingPlayer):1' in replay
assert 'data().battleData.startingPlayer=playbackStarter;\n                callback();' in replay
assert 'if(!isPlaying()||closing||started||token!=generation||vsScreen!==screen)return;' in replay
assert 'knownRanks=false;playbackStarter=1' in replay
assert 'r.status1[0].AP!=(r.startingPlayer==1?1:2)' in replay
assert 'r.status2[0].AP!=(r.startingPlayer==2?1:2)' in replay
assert 'closingProgress:p,played:q.played===true,rewardBox:0' in season and 'closed.rewardBox=reward.box' in season
assert 'if(q.closed.length>12)q.closed.shift();' in season
assert 'state.progress=' not in season
assert 'return dm.playingVSComputer&&!LocalArenaMatch.rankedOpeningActive(dm);' in Path('scripts/fix_admin_ui.py').read_text()
def methods(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMScreenBattle' not in classes:continue
        def code(c,n):
            rr=g.Reader(abc,bodies[classes[c][n][1]][0]);nn=rr.many(5)[-1];return abc[rr.p:rr.p+nn]
        return names,code
    raise AssertionError('No game ABC')
_,old=methods('raw_assets/bmmClientCC.swf');names,new=methods(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
ap,=[i for i,v in names.items() if v[2]=='localRankedInitialPveAP']
base=old('BMScreenBattle','initPlayerData');patched=new('BMScreenBattle','initPlayerData')
prefix=b'\x60'+g.enc(admin)+b'\x63'+g.enc(5)
receiver=b'\x60'+g.enc(1294)+b'\x66'+g.enc(17615)
campaign=b'\x62'+g.enc(5)+b'\x02'+b'\x66'+g.enc(17615)
native_ap=bytes.fromhex('60852b66ef38');scoped_ap=b'\x62'+g.enc(5)+b'\x66'+g.enc(ap)
assert base.count(native_ap)==1 and len(native_ap)==len(scoped_ap)
assert patched==base[:2]+prefix+base[2:].replace(receiver,campaign,1).replace(native_ap,scoped_ap,1)
battle=(native/'screens/BMScreenBattle.as').read_text()
for anchor in ['private const AP_MAX:SafeInt = new SafeInt(2)','private const AP_ONE:SafeInt = new SafeInt(1)','_currentPlayerID = dataM.player2PlayerID','this.initializeBattleReport();','this.tryToStartFirstTurn();']:
    assert anchor in battle
# Native opening chooses current actor, with no format branch in init.
assert new('BMScreenBattle','startNewBattleSuccessSub')==old('BMScreenBattle','startNewBattleSuccessSub')
assert new('BMScreenBattle','tryToStartFirstTurn')==old('BMScreenBattle','tryToStartFirstTurn')
# Native local AI still owns turn scheduling.
print('PASS: ranked reservation/legacy replay source scope, exact localized native AP patch and starter assignment; Android pending.')
