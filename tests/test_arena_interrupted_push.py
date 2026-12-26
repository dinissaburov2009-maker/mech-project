"""Compare v99 baseline and R2 compiled SWFs; execute the actual inserted branch.
Run from repo root: python tests/test_arena_interrupted_push.py BASELINE.swf R2.swf.
"""
import sys
from pathlib import Path
src=Path('tools/local_campaign.py').read_text();g={'__name__':'notmain'};exec(src,g)
def game(path):
 for tag,w,d in g['read_swf'](str(path))[2]:
  if tag!=82:continue
  a=d[d.index(b'\0',4)+1:];names,classes,bodies=g['parse'](a)
  if 'BMScreenBattle' in classes:return a,names,classes,bodies
 raise AssertionError('missing game')
def code(s,cls,m):
 a,names,classes,bodies=s;st,e,h=bodies[classes[cls][m][1]];r=g['Reader'](a,st);r.many(4);n=r.u();return a[r.p:r.p+n]
assert len(sys.argv)==3, 'pass exact v99 baseline then R2 SWF'
base=game(sys.argv[1]);new=game(sys.argv[2]);names=new[1]
assert base[1]==new[1]
old=code(base,'BMMechBattleData','endCurrentPush');got=code(new,'BMMechBattleData','endCurrentPush')
prefix=old[10:old.index(bytes.fromhex('a2a161d802'))+1]
end=old[old.index(bytes.fromhex('a2a161d802'))+2:]
assert got[10:10+len(prefix)]==prefix and got.endswith(end)
assert got[6]==0x12 and 10+int.from_bytes(got[7:10],'little',signed=True)==len(got)-1
segment=got[10+len(prefix):len(got)-len(end)]
# Interpret the actual new branch block, not a separately reimplemented formula.
def qname(n):
 ids=[i for i,v in names.items() if v[2]==n];assert len(ids)==1;return ids[0]
def simulate(fromback,local,replay,x,dist,scale):
 pc=0;stack=[x,dist*scale];count=0
 def u():
  nonlocal pc
  v=0;shift=0
  while True:
   b=segment[pc];pc+=1;v|=(b&127)<<shift;shift+=7
   if not b&128:return v
 while pc<len(segment):
  count+=1;assert count<30
  op=segment[pc];pc+=1
  if op==0xd0:stack.append('this')
  elif op==0x66:
   assert u()==8820 and stack.pop()=='this';stack.append(fromback)
  elif op==0x60:
   assert u()==qname('MechAdmin');stack.append('class')
  elif op==0x46:
   n=u();assert u()==0 and stack.pop()=='class'
   assert n in (qname('localArenaFullCombat'),qname('localReplayIsPlaying'))
   stack.append(local if n==qname('localArenaFullCombat') else replay)
  elif op in (0x10,0x11,0x12):
   jump=int.from_bytes(segment[pc:pc+3],'little',signed=True);pc+=3
   if op==0x10 or bool(stack.pop())==(op==0x11):pc+=jump
   assert 0<=pc<=len(segment)
  elif op in (0xa0,0xa1):
   v=stack.pop();w=stack.pop();stack.append(w+v if op==0xa0 else w-v)
  else:raise AssertionError((pc,hex(op)))
 assert len(stack)==1;return stack[0]
count=0
for scope in (False,True):
 for replay in (False,True):
  for fromback in (False,True):
   for width in (8,10):
    for i in range(width):
     for d in range(1,4):
      for scale in (-1,1):
       x=100+200*i;dist=200*d
       r=simulate(fromback,scope,replay,x,dist,scale)
       expected=x+dist*scale if scope and fromback and not replay else x-dist*scale
       assert r==expected,(scope,replay,fromback,x,dist,scale,r,expected);count+=1
assert simulate(True,True,False,100,200,1)==300
assert simulate(True,True,False,1900,200,-1)==1700
for cls,m in [('BMScreenBattle','pushMech'),('BMScreenBattle','fireLocallyCalculationsSub_pushPull'),('BMScreenBattle','getAvailableStep'),('BMMechBattleData','pushMe'),('BMMechBattleData','pushMeHandler'),('BMBattleTurnData','set_step'),('BMScreenBattle','pushAnimEnded')]:assert code(base,cls,m)==code(new,cls,m),(cls,m)
print('PASS: actual AVM2 branch interpreter',count,'cases, local interrupted fromBack sign matches native normal completion; other scopes/variants identical. No delay/clamp. Native ordinary push, fire, movement, step and callback untouched.')
