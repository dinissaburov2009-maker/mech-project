from pathlib import Path
import sys
src=Path('tools/local_campaign.py').read_text();g={'__name__':'notmain'};exec(src,g)
def game(path):
 for tag,w,d in g['read_swf'](str(path))[2]:
  if tag!=82:continue
  a=d[d.index(b'\0',4)+1:];names,classes,bodies=g['parse'](a)
  if 'BMScreenBattle' in classes:return a,names,classes,bodies
 raise AssertionError('missing game')
def code(s,cls,m):
 a,names,classes,bodies=s;st,e,h=bodies[classes[cls][m][1]];r=g['Reader'](a,st);r.many(4);n=r.u();return a[r.p:r.p+n]
assert len(sys.argv)==3, 'usage: test_arena_boundary.py BASELINE_SWF CANDIDATE_SWF'
base=game(Path(sys.argv[1]));new=game(Path(sys.argv[2]));names=new[1]
def mn(n):
 x=[i for i,v in names.items() if v[2]==n];assert len(x)==1;return g['enc'](x[0])
cls=mn('MechAdmin')
clamp=b'\x60'+cls+b'\xd2\x46'+mn('localArenaBoundaryStep')+b'\x01\xd6'
reconcile=b'\x60'+cls+b'\xd0\x66'+g['enc'](10439)+b'\xd0\x66'+g['enc'](8950)+b'\x4f'+mn('localArenaBoundaryAfterPush')+b'\x02'
a=code(base,'BMBattleTurnData','set_step');assert code(new,'BMBattleTurnData','set_step')==a[:2]+clamp+a[2:]
a=code(base,'BMScreenBattle','pushAnimEnded');assert code(new,'BMScreenBattle','pushAnimEnded')==a[:-1]+reconcile+a[-1:]
for cls,m in [('BMScreenBattle','pushMech'),('BMScreenBattle','fireLocallyCalculationsSub_pushPull'),('BMScreenBattle','getAvailableStep'),('BMMechBattleData','pushMe'),('BMMechBattleData','pushMeHandler'),('BMMechBattleData','endCurrentPush')]:
 assert code(base,cls,m)==code(new,cls,m),(cls,m)
# Exhaustive integer boundary properties for 5..12 tile maps. This does not
# substitute for a live test with the actual recoil animation.
for n in range(5,13):
 for start in range(n):
  for displacement in range(-4,5):
   x=start+displacement;bounded=max(0,min(n-1,x));assert 0<=bounded<n
   if 0<=x<n:assert bounded==x
print('PASS: exact two native hooks; unchanged combat/push methods; finite bounds cases')
