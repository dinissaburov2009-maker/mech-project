"""Authored native eight-emote panel for local Arena; never send to a server."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

def methods(path):
 for tag,_,b in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenBattle' not in classes:continue
  def code(c,m):
   r=g.Reader(abc,bodies[classes[c][m][1]][0]);h=r.many(5);return h,abc[r.p:r.p+h[-1]]
  return names,code
 raise AssertionError('missing native game')
_,raw=methods('raw_assets/bmmClientCC.swf')
names,new=methods(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
a,=[i for i,v in names.items() if v[2]=='MechAdmin']
hud,=[i for i,v in names.items() if v[2]=='localArenaHudType']
ctl,=[i for i,v in names.items() if v[2]=='localArenaHidePveControls']
read=bytes.fromhex('60852b66ab36');test=bytes.fromhex('600a66e79101')
for m in ('startNewBattleSuccess','takeDamage','initTopInterfaceButtons'):
 h,orig=raw('BMScreenBattle',m);h2,actual=new('BMScreenBattle',m)
 assert orig.count(read+test)==1 and actual.count(read+test)==0
 # Only added locals and the local competitive HUD type query; exact peer
 # gameType and all native PVP branches other than the emote check survive.
 prefix=b'\x60'+g.enc(a)+b'\x46'+g.enc(hud)+b'\x00\x63'+g.enc(h[1])
 edited=orig.replace(read+test,g.pad(b'\x62'+g.enc(h[1]),len(read))+test)
 expected=edited[:2]+prefix+edited[2:]
 if m=='initTopInterfaceButtons':expected=expected[:-1]+b'\x60'+g.enc(a)+b'\x4f'+g.enc(ctl)+b'\x00\x47'
 assert actual==expected and h2[1]==h[1]+1,m
for m in ('sendChatMessageClicked','emoteClicked','openMe','closeMe','refreshScreen'):
 assert new('BMScreenBattleInterfaceEmotes',m)==raw('BMScreenBattleInterfaceEmotes',m),m
src=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/screens/BMScreenBattleInterfaceEmotes.as').read_text()
assert 'TOTAL_EMOTES:uint = 8' in src and 'if(BattleTypeResolver.isBattleOnServer)' in src
assert 'screensM.screenBattle.activateTaunt(_loc3_,param1)' in src
assert 'if(BattleTypeResolver.isBattleOnServer == false)' in src and 'sendMessageSuccess(_loc4_,_loc6_)' in src
assert 'ranked && opponentProgress>0 && fullCombat(dm)' in Path('scripts/LocalArenaMatch.as').read_text()
print('Original native eight-emote panel, native local text/taunt, and exact cleanup/UI gating verified; no network route enabled.')
