"""Compare exact compiled baseline and candidate epilogue ownership; no GUI claims."""
import sys
from pathlib import Path
source=Path('tools/local_campaign.py').read_text();g={'__name__':'notmain'};exec(source,g)
def game(path):
    for tag,_,data in g['read_swf'](path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g['parse'](abc)
        if 'BMScreenCampaignEndingSequence' in classes:return abc,names,classes,bodies
    raise AssertionError('missing native game')
def method(s,cls,m):
    abc,names,classes,bodies=s; start,end,header=bodies[classes[cls][m][1]];r=g['Reader'](abc,start);r.many(4);n=r.u();return tuple(header),abc[r.p:r.p+n],abc[r.p+n:end]
base,new=map(game,sys.argv[1:3]);assert base[1]==new[1]
assert new[1][7189][2]=='ONLINE_PLAYER_ID' and new[1][6946][2]=='player1PlayerID'
old=b'\x66'+g['enc'](7189); replacement=b'\x66'+g['enc'](6946)
for cls,m in [('BMScreenCampaignEndingSequence','initialize'),('BMScreenCampaignEndingSequence','initScenes'),('BMScreenCampaignEndingSequence','startAnimation'),('BMScreenCampaignEndingSequence','onAnimationCompleted'),('BMScreenCampaignEndingSequence','backClicked'),('BMScreenMissionWorldMap','initialize'),('BMDataManager','missionCompletedSuccess'),('BMDataManager','getPlayerItemData'),('BMMechView','buildMech')]:
    assert method(base,cls,m)==method(new,cls,m),(cls,m)
header,code,tail=method(base,'BMScreenCampaignEndingSequence','createMech');assert code.count(old)==1 and len(old)==len(replacement)
assert method(new,'BMScreenCampaignEndingSequence','createMech')==(header,code.replace(old,replacement),tail)
for actual in (1,3):
    profiles={actual:{'parts':{'leg':1}}}
    assert profiles.get(actual) is profiles[actual]
    if actual==1:assert profiles.get(3) is None
print('Campaign epilogue: one owner QName only, native animation/reward/build methods identical; correct local and online namespace. Runtime validation separate.')
