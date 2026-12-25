"""Verify native GreenSock normalization does not change any other method bytes."""
import sys
sys.path[:0]=['scripts','tools']
import local_campaign as g,fix_greensock_repeat as p

def methods(path):
 for t,_,d in g.read_swf(path)[2]:
  if t!=82:continue
  a=d[d.index(b'\0',4)+1:]; n,c,b=g.parse(a)
  if 'TimelineMax' in c:return a,c,b
 raise AssertionError('main ABC missing')

def code(a,body):
 x,y,h=body;r=g.Reader(a,x);r.many(4);l=r.u();return a[r.p:r.p+l],h,a[r.p+l:y]

a,rc,rb=methods('raw_assets/bmmClientCC.swf');b,nc,nb=methods(sys.argv[1])
for idx,label,old,keep in p.SITES:
 o,h,e=code(a,rb[idx]);n,nh,ne=code(b,nb[idx]);pos=o.index(old)
 assert n==o.replace(old,keep+p.NORMALIZE),label
 assert e==ne==b'\0' and nh[1:]==h[1:]
 # Conservative branch scan includes real branches and operand false positives.
 for i in range(len(o)-3):
  if 0x0c<=o[i]<=0x1a:
   target=i+4+int.from_bytes(o[i+1:i+4],'little',signed=True)
   if 0<=target<len(o):assert not ((i<pos and target>=pos) or (i>=pos and target<pos)),label
 # No switch in source methods; conservative inspect any byte that could be one.
 for i in range(len(o)-3):
  if o[i]!=0x1b:continue
  try:
   r=g.Reader(o,i+4);count=r.u()
   if count>len(o):continue
   offsets=[o[i+1:i+4]]+[o[r.p+j*3:r.p+(j+1)*3] for j in range(count+1) if r.p+(j+1)*3<=len(o)]
   for off in offsets:
    target=i+int.from_bytes(off,'little',signed=True)
    if 0<=target<len(o):assert not ((i<pos and target>=pos) or (i>=pos and target<pos)),label
  except (IndexError,ValueError):pass
# Repeat setter/getter and native render/timing functions stay exact.
for owner,methods in rc.items():
 if owner not in ('TweenMax','TimelineMax'):continue
 for name,(_,idx) in methods.items():
  if name=='invalidate':continue
  assert code(a,rb[idx])[0]==code(b,nb[idx])[0],(owner,name)
print('GreenSock repeat: exact four finite-conversion guards; original native timing, explicit repeat setter and render methods unchanged.')
