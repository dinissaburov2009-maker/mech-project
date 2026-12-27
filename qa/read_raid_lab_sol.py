"""Read-only AMF3 SOL fixture parser for synthetic LAB verification."""
import struct,json,sys
from pathlib import Path
class AMF:
 def __init__(self,b,i):self.b=b;self.i=i;self.strings=[];self.objects=[];self.traits=[]
 def take(self,n):
  x=self.b[self.i:self.i+n];self.i+=n
  if len(x)!=n:raise ValueError('truncated')
  return x
 def byte(self):return self.take(1)[0]
 def u29(self):
  n=0
  for _ in range(3):
   b=self.byte();n=(n<<7)|(b&127)
   if b<128:return n
  return (n<<8)|self.byte()
 def string(self):
  h=self.u29()
  if h&1==0:return self.strings[h>>1]
  n=h>>1
  if not n:return ''
  s=self.take(n).decode('utf8');self.strings.append(s);return s
 def value(self):
  t=self.byte()
  if t in (0,1):return None
  if t==2:return False
  if t==3:return True
  if t==4:
   v=self.u29();return v-(1<<29) if v&(1<<28) else v
  if t==5:return struct.unpack('>d',self.take(8))[0]
  if t==6:return self.string()
  if t in (7,11,12):
   h=self.u29()
   if h&1==0:return self.objects[h>>1]
   v=self.take(h>>1).hex();self.objects.append(v);return v
  if t==8:
   h=self.u29()
   if h&1==0:return self.objects[h>>1]
   v=struct.unpack('>d',self.take(8))[0];self.objects.append(v);return v
  if t==9:
   h=self.u29()
   if h&1==0:return self.objects[h>>1]
   d={};a=[];index=len(self.objects);self.objects.append(a);n=h>>1
   while True:
    k=self.string()
    if not k:break
    d[k]=self.value()
   for _ in range(n):a.append(self.value())
   if d:
    d['$dense']=a;self.objects[index]=d;return d
   return a
  if t==10:
   h=self.u29()
   if h&1==0:return self.objects[h>>1]
   if h&2==0:dynamic,external,klass,fields=self.traits[h>>2]
   else:
    external=bool(h&4);dynamic=bool(h&8);klass=self.string();fields=[self.string() for _ in range(h>>4)];self.traits.append((dynamic,external,klass,fields))
   if external:raise ValueError('external object '+klass)
   d={};self.objects.append(d)
   for k in fields:d[k]=self.value()
   if dynamic:
    while True:
     k=self.string()
     if not k:break
     d[k]=self.value()
   return d
  raise ValueError(f'AMF marker {t} at {self.i-1}')
def parse(b):
 assert b[:2]==b'\x00\xbf' and b[6:10]==b'TCSO' and struct.unpack('>I',b[2:6])[0]==len(b)-6
 n=struct.unpack('>H',b[16:18])[0];i=18+n;assert b[i:i+4]==b'\x00\x00\x00\x03';a=AMF(b,i+4);d={}
 while a.i<len(b):
  k=a.string();d[k]=a.value();assert a.byte()==0
 return d
if __name__=='__main__':
 for p in sys.argv[1:]:
  d=parse(Path(p).read_bytes());print(p,{k:d['profile'].get(k) for k in ['missionID','mission_layout','currentStoryID','currentMissionSlot','gold','tokens','XP','level','battleCredits']},'items',len(d['items']),'raidMap',d.get('mechLocalRaidMapPractice'),'arena',{k:d.get('mechLocalArena',{}).get(k) for k in ['sequence','progress','wins','losses','pending']})
