"""Verify original VS continuation is wrapped, never replaced with direct bypass."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
source=Path('scripts/LocalVS.as').read_text()
assert 'dm.battleType!="mission"' in source and 'dm.player1PlayerID!=dm.LOCAL_PLAYER_ID' in source
assert 'dm.player2PlayerID!=dm.LOCAL_OPPONENT_ID' in source and 'isRaidInProgress()' in source
assert 'if(state.done) return;' in source and 'clearTimeout(state.timer)' in source
assert 'screens.isScreenOpened(sm.SCR_BATTLE)' in source and 'screens.screenVS===screen' in source
assert '},15000)' in source
def abc_for(file):
 for tag,_,data in g.read_swf(file)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenVS' in classes:return abc,names,classes,bodies
 raise AssertionError('No native game ABC')
def code(abc,classes,bodies,cls,name):
 r=g.Reader(abc,bodies[classes[cls][name][1]][0]);n=r.many(5)[-1];return abc[r.p:r.p+n]
a,n,c,b=abc_for(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
o,on,oc,ob=abc_for('raw_assets/bmmClientCC.swf')
assert code(a,c,b,'BMSinglePlayerManager','startBattle_phase2')==code(o,oc,ob,'BMSinglePlayerManager','startBattle_phase2')
admin,=[i for i,v in n.items() if v[2]=='MechAdmin']
assert n[admin+8][2]=='wrapLocalVS'
w=code(a,c,b,'BMScreenVS','addStartPVEBattleFunction')
assert b'\x60'+g.enc(admin)+b'\xd0\xd1\x46'+g.enc(admin+8)+b'\x02' in w
assert code(a,c,b,'BMScreenVS','opponentFoundCloseScreen')==code(o,oc,ob,'BMScreenVS','opponentFoundCloseScreen')
original_clean=code(o,oc,ob,'BMScreenBattle','cleanBattle')
new_clean=code(a,c,b,'BMScreenBattle','cleanBattle')
clear=bytes.fromhex('d02768dd52d02768de52')
guard=bytes.fromhex('608e2b46b54300')+g.jump(len(clear),0x11)+clear
assert new_clean==original_clean[:2]+guard+original_clean[2:]
print('Native VS sequence retained; local mission continuation and real-tutorial reward gate verified.')
