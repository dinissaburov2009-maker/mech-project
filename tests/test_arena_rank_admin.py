"""Local rank ceremony uses native assets and actual prior/current progress."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:rank=json.loads(z.read('original_capture_clean.json'))['initial']['general']['rankPerLadderProgressList']
assert len(rank)==126 and rank[36]==15 and rank[91]==5 and rank[119]==1 and rank[1]==25
arena=Path('scripts/LocalArena.as').read_text(); match=Path('scripts/LocalArenaMatch.as').read_text(); admin=Path('scripts/AdminUI.as').read_text()
setter=arena[arena.index('public static function setLocalRank'):arena.index('public static function teamForRank')]
assert 'rank<1||rank>25' in setter and 'dm.getLadderProgressBaseByRank(rank)' in setter and 'dm.getLadderRankByProgress(target)!=rank' in setter
assert 'LocalArenaMatch.active||screens().isBattleOpened()' in setter and 's.progress=target;p.ladderProgress=target;p.lastLadderProgress=target' in setter
assert 's.progress=old;p.ladderProgress=before;p.lastLadderProgress=last' in setter and 'guestSharedObject.flush()' in setter
assert not any(x in setter for x in ('p.gold','p.tokens','s.wins','s.losses','addPlayerItemDataToInventory','award('))
assert 'var presets:Array=[25,15,5,1]' in admin and 'Math.max(1,Math.min(25,LocalArena.localRank(dm)+delta))' in admin
assert 'screen.mcLadderRankDisplay.addRank()' in arena and 'screen.mcLadderRankDisplay.showRankInfo()' in arena
assert match.index('rankBefore=uint(snapshot.progress)')<match.index('LocalArena.settle(state,id,won?')
cont=match[match.index('public static function continueResult'):match.index('public static function surrender')]
assert 'if(closing)return true;closing=true;' in cont and 'rankedResult && rankBefore!=state.progress && sm.isBattleOpened()' in cont
assert 'p.lastLadderProgress=rankBefore;p.ladderProgress=state.progress' in cont
assert cont.index('sm.addScreen(C.SCR_LADDER_STATUS)')<cont.index('sm.screenLadderStatus.refreshScreen()')<cont.index('screen.removeMe()')
assert 'closeSettledBattle(sm.screenBattle)' in cont
assert 'dm.myProfile.lastLadderProgress=rankBefore;' in match

def methods(path):
 for tag,_,data in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenLadderStatus' not in classes:continue
  def code(c,n):
   rr=g.Reader(abc,bodies[classes[c][n][1]][0]);nn=rr.many(5)[-1];return abc[rr.p:rr.p+nn]
  return code
 raise AssertionError('No game ABC')
old=methods('raw_assets/bmmClientCC.swf');new=methods(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
for cls,name in [('BMScreenLadderStatus','refreshScreen'),('BMScreenLadderStatus','closeClicked'),('BMScreenLadderStatus','animationTasksHandler'),('BMLadderRankDisplay','showRankInfo'),('BMLadderRankDisplay','createRankStars')]:
 assert old(cls,name)==new(cls,name),(cls,name)
assert new('BMScreenTransitionsManager','multiplayerLadderClicked')==bytes.fromhex('d030d02768d17fd0d168c27fd02768c37fd02cc5d9024fd67f0147')
body=bytes.fromhex('d066c27f120e0000d04fe67f00d02768c27f10140000d02668c17fd05dbb01d066e67f4abb010168c87f')
assert old('BMScreenTransitionsManager','openMultiplayerLadder').endswith(body+b'\x47')
assert new('BMScreenTransitionsManager','openMultiplayerLadder')==b'\xd0\x30'+bytes.fromhex('60862b602566dc9201469a3f01')+g.jump(len(body),0x11)+body+b'\x47'
print('Native rank animation and ladder status unchanged; safe original lobby transition restored; ADMIN exact captured rank base, no rewards.')
