"""Factory collection page 20, preserving original queues and two-row native UI.

Usage: python3 tests/test_factory_batch20.py input_idle.swf output_layout.swf
Geometry/arithmetic/fault cases below are independent model checks, not Android.
"""
from copy import deepcopy
from pathlib import Path
import random,sys,math,json,re
sys.path.insert(0,str(Path('scripts').resolve()));import fix_factory_cards20 as f;import offline_catalog as c
G=f.g;p=Path('scripts/LocalBase.as').read_text()
assert 'FACTORY_BATCH_LIMIT:int = 20' in p
assert 'ready>=0&&ready<=b.itemsInQueue' in p
assert 'var batch:int=Math.min(ready,FACTORY_BATCH_LIMIT)' in p
assert 'isScreenOpened(screenClass.SCR_ITEM_CARDS))return;' in p
assert p.index('checkFactoryBatchSpace(dm,player,b.itemTypeInQueue,batch)')<p.index('take=craft(dm,b.itemTypeInQueue,batch)')<p.index('b.itemsInQueue-=batch;')<p.index('awardedIDs.push(dm.addPlayerItemDataToInventory')<p.index('dm.saveGuestData("base")')<p.index('showFactoryRewards(dm,take,awardedIDs)')
space=p[p.index('private static function checkFactoryBatchSpace'):p.index('// The native BaseBuilding reward handler')]
assert '(recipe==15&&ignoreKits)?0:count' in space and 'check(dm.getNumOfInventoryItemsForInventorySize()+added<=limit.maxSize' in space
assert 'ready=b.itemsInQueue;\n                        b.queueFinishTime=now;' in p
for token in ('slots=previous','player.gold=oldGold','player.tokens=oldTokens','holder.items.length=length','holder.playerItemIDCounter=counter','holder.updateExistingPlayerItemIDs()','dm.guestSharedObject.data.mechBaseSnapshot=before','dm.saveGuestData("base-rollback")'):
 assert token in p,token
source=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/screens/itemCards/BMScreenItemCards.as').read_text()
assert 'return 8;\n      }\n      \n      private function getMaxCardRows()' in source and 'return this.numCardsToDisplay > 5 ? 2 : 1;' in source
assert 'this.getMaxCardsInRow()' in source and 'this._itemIDs.length % this.getMaxCardsInRow()' in source
# Confirm exact currently compiled recipe groups (preflight capacity matches
# every allowed ID, not only probability rows with nonzero mass).
rows=c.catalog()[0];by={r['itemID']:r for r in rows};_,_,pools=c.drop_pools(rows)
for i in range(1,21):
 assert pools[i] and all((by[j]['type']=='kit')==(i==15) for j in pools[i]),i
# Exact native output diff: only the two display methods changed, all other
# native method bodies and tags exact to the compiled input.
base,patched=map(Path,sys.argv[1:3]);v,h,t=G.read_swf(str(base));v2,h2,t2=G.read_swf(str(patched));assert v==v2 and h==h2 and len(t)==len(t2)
changes=[(a,b)for a,b in zip(t,t2) if a[2]!=b[2]];assert len(changes)==1
(a,b),=changes;assert a[0]==b[0]==82
getabc=lambda d:d[d.index(b'\0',4)+1:];x,y=getabc(a[2]),getabc(b[2]);names,cls,body=G.parse(x);n2,c2,b2=G.parse(y);assert names==n2 and cls==c2 and body.keys()==b2.keys()
def method(abc,b):
 s,e,head=b;r=G.Reader(abc,s);size=r.many(5)[-1];return head,abc[r.p:r.p+size],abc[r.p+size:e]
ids={cls[f.OWNER][f.COL][1]:(f.ORIG_COL,f.EXPECT_COL),cls[f.OWNER][f.SCALE][1]:(f.ORIG_SCALE,f.EXPECT_SCALE)}
for m in body:
 if m not in ids:assert method(x,body[m])==method(y,b2[m]),m
 else:
  old,new=ids[m];assert method(x,body[m])[1]==old and method(y,b2[m])[1]==new
# Every branch in compact guard falls through to exact original body on
# failed guard, return9/10 branch excludes out-of-scope count.
assert f.EXPECT_COL[:2]==f.ORIG_COL[:2] and f.EXPECT_COL[2+len(f.GUARD):]==f.ORIG_COL[2:]
pos=0
for expr,branch in ((f.PACKAGE+b'\x24\x01',0x14),(f.EXTRA,0x11),(f.COUNT+b'\x24\x10',0x0e),(f.COUNT+b'\x24\x14',0x0d),(f.BASE_OPEN,0x12)):
 assert f.GUARD[pos:pos+len(expr)]==expr;pos+=len(expr);assert f.GUARD[pos]==branch
 assert pos+4+int.from_bytes(f.GUARD[pos+1:pos+4],'little',signed=True)==len(f.GUARD);pos+=4
assert f.GUARD[pos:]==f.TAIL
assert f.TAIL[len(f.COUNT)+2]==0x0d and int.from_bytes(f.TAIL[len(f.COUNT)+3:len(f.COUNT)+6],'little',signed=True)==3
# Native rendered positions (same native getCardXPosition/getCardYTarget)
# with the compact branch. No hidden 3rd row; scale bounds equal original.
def oldcols(n):
 if n<=5:return n
 if n<=6:return 3
 if n<=8:return 4
 if n<=10:return 5
 if n<=12:return 6
 if n<=14:return 7
 return 8
def columns(n,base=True,package=1,extra=False):return math.ceil(n/2) if base and package==1 and not extra and 17<=n<=20 else oldcols(n)
geo=0
for n in range(1,1001):
 for b in (True,False):
  for pkg in (1,2,5,700):
   for extra in (False,True):
    col=columns(n,b,pkg,extra)
    if not (b and pkg==1 and not extra and 17<=n<=20):assert col==oldcols(n)
    if n<=20 and (n<=16 or b and pkg==1 and not extra):
     assert col*(1 if n<=5 else 2)>=n
     scale=1 if n<=5 else .65*min(1,8/col)
     positions=[]
     for i in range(n):
      row=i//col+1;nc=n%col if row>1 and row==2 and n%col>0 else col
      x=(i-col*(row-1))*150-(150*nc-1)/2+75;y=0 if n<=5 else (-115 if row==1 else 115)
      positions.append((x*scale,y*scale));assert abs(x*scale)+75*scale<=390.4+1e-8
     assert len(set(positions))==n
     for i,(x,y) in enumerate(positions):
      for x2,y2 in positions[i+1:]:assert abs(x-x2)>=150*scale-1e-8 or abs(y-y2)>=230*scale-1e-8
    geo+=1
# Deterministic independent transaction model: native ready count and capped
# award, same queue deadline, exact skip payment, full inventory and rollback.
def ready(s,now,t):return max(s['count']*t-max(s['deadline']-now,0),0)//t
class Queue:
 def __init__(self,count,deadline,t=30,gold=10000,tokens=100,cap=10000,recipe=1,ignore=True):
  self.state={'count':count,'deadline':deadline,'gold':gold,'tokens':tokens,'items':[],'seq':1};self.t=t;self.cap=cap;self.recipe=recipe;self.ignore=ignore;self.rng=random.Random(67);self.draws=0
 def claim(self,now,skip=False,cost=0,open=False,fail=False):
  before=deepcopy(self.state);s=deepcopy(before);r=ready(s,now,self.t)
  if skip:r=s['count'];s['deadline']=now
  if r<=0 or open or (skip and cost>before['tokens']):return False
  batch=min(20,r);add=0 if self.recipe==15 and self.ignore else batch
  occupied=0 if self.recipe==15 and self.ignore else len(s['items'])
  if occupied+add>self.cap:return False
  for _ in range(batch):
   i=self.rng.choice(pools[self.recipe]);self.draws+=1;s['items'].append((s['seq'],i));s['seq']+=1
  s['count']-=batch;s['tokens']-=cost if skip else 0
  if fail:return False # no durable/revealed reward; original rollback
  self.state=s;return batch
now=4000;checks=0
for n in (0,1,16,17,20,21,30,40,41,1000):
 for ready_count in sorted(set((0,min(1,n),min(16,n),min(17,n),min(20,n),min(21,n),n))):
  deadline=now+30*(n-ready_count);q=Queue(n,deadline)
  total=0
  while ready_count>total:
   old=deepcopy(q.state);result=q.claim(now);assert result==min(20,ready_count-total)
   total+=result;assert q.state['count']==n-total and q.state['deadline']==deadline and q.state['gold']==old['gold'] and q.state['tokens']==old['tokens']
   assert ready(q.state,now,30)==ready_count-total and len(q.state['items'])==total and len({i for i,_ in q.state['items']})==total
   saved=deepcopy(q.state);draws=q.draws;assert not q.claim(now,open=True);assert q.state==saved and q.draws==draws
   checks+=1
  saved=deepcopy(q.state);draws=q.draws;assert not q.claim(now) and q.state==saved and q.draws==draws
  # Remaining physically unfinished cards naturally become ready once.
  while q.state['count']:
   before_n=q.state['count'];assert q.claim(deadline)==min(20,before_n)
  assert len(q.state['items'])==n and len({i for i,_ in q.state['items']})==n and q.state['deadline']==deadline
  # A separate skip accelerates the entire original unfinished remainder.
  q=Queue(n,deadline);before=deepcopy(q.state);batch=q.claim(now,skip=True,cost=5)
  if n==0:assert not batch and q.state==before
  else:
   assert batch==min(20,n) and q.state['tokens']==95 and q.state['deadline']==now and ready(q.state,now,30)==n-batch
   while q.state['count']:
    before_n=q.state['count'];assert q.claim(now)==min(20,before_n);assert q.state['tokens']==95 and q.state['deadline']==now
   assert len(q.state['items'])==n
  checks+=1
for recipe in (1,15,20):
 for ignore in (True,False):
  for cap in (0,1,16,17,19,20,21):
   q=Queue(21,now,cap=cap,recipe=recipe,ignore=ignore);before=deepcopy(q.state);draw=q.draws
   result=q.claim(now,skip=True,cost=5);fits=(recipe==15 and ignore) or cap>=20
   if fits:assert result==20 and q.state['count']==1 and q.state['tokens']==95
   else:assert not result and q.state==before and q.draws==draw
   checks+=1
for skip in (False,True):
 q=Queue(21,now,tokens=10);before=deepcopy(q.state);assert not q.claim(now,skip=skip,cost=5,fail=True) and q.state==before
 q=Queue(21,now,tokens=1);before=deepcopy(q.state);draw=q.draws;assert not q.claim(now,skip=True,cost=5) and q.state==before and q.draws==draw
 checks+=1
print(f'Factory batch20 PASS: two native layout methods only; {len(body)-2} others exact, all20 capacity pool types, {geo} geometry scope and {checks} queue/skip/capacity/fault cases.')
