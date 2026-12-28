"""One-off explicitly synthetic legal mythic team for native driver QA.
Preserves an idle synthetic guest profile, replaces only inventory with legal
catalog parts, does not change Raid enemies, or award any real account.
"""
import base64,hashlib,json,math,struct,sys
from pathlib import Path
sys.path.insert(0,'qa');sys.path.insert(0,'scripts')
from read_raid_lab_sol import parse
from offline_catalog import catalog
def u29(n):
 n&=0x1fffffff
 if n<128:return bytes([n])
 if n<16384:return bytes([128|(n>>7),n&127])
 if n<2097152:return bytes([128|(n>>14),128|((n>>7)&127),n&127])
 return bytes([128|(n>>22),128|((n>>15)&127),128|((n>>8)&127),n&255])
def string(s):
 b=s.encode('utf8');return u29(len(b)*2+1)+b
def value(v):
 if v is None:return b'\x01'
 if v is False:return b'\x02'
 if v is True:return b'\x03'
 if isinstance(v,int) and -(1<<28)<=v<(1<<28):return b'\x04'+u29(v)
 if isinstance(v,(int,float)):return b'\x05'+struct.pack('>d',v)
 if isinstance(v,str):return b'\x06'+string(v)
 if isinstance(v,list):return b'\x09'+u29(len(v)*2+1)+b'\x01'+b''.join(value(x) for x in v)
 if isinstance(v,dict):
  assert '$dense' not in v
  return b'\x0a\x0b\x01'+b''.join(string(k)+value(x) for k,x in v.items())+b'\x01'
 raise TypeError(type(v))
def encode(b,root):
 n=struct.unpack('>H',b[16:18])[0];i=18+n+4
 data=b[:i]+b''.join(string(k)+value(v)+b'\x00' for k,v in root.items())
 return data[:2]+struct.pack('>I',len(data)-6)+data[6:]
row=json.loads(Path('qa/raid467-r13-quit-runtime-fixtures.json').read_text())['files']['r13-baseline.sol']
b=base64.b64decode(row['sol_base64']);assert hashlib.sha256(b).hexdigest()==row['sha256']
x=parse(b);assert parse(encode(b,x))==x
assert x['profile']['missionID']==0 and x['mechLocalRaidMapPractice']['pending'] is None
ids={a['itemID']:a for a in catalog()[0]};items=[];report=[]
parts=[('leg',0,41556),('sideWeapon',1,40092),('sideWeapon',2,40220),('sideWeapon',3,40196),('topWeapon',1,40276),('topWeapon',2,41340),('drone',0,41316),('module',1,41580),('module',2,41580),('module',3,41580),('module',4,41540),('module',5,41612),('module',6,41268)]
for slot,torso in [(1,40980),(2,40460)]:
 records=[]
 for kind,equipment,i in [('torso',0,torso)]+parts:
  a=ids[i];assert a['type']==kind and a['displayLevel']==50 and a['level']==238 and not a.get('isDeprecated')
  items.append(dict(playerItemID=len(items)+1,itemID=i,weight=a['weight'],equipmentType=kind,equipmentID=equipment,equipped=slot,power=a['minPowerToHave'],durability=0,colorID=0));records.append(a)
 weight=sum(a['weight'] for a in records);assert weight<=1000
 summary={k:sum(a[k] for a in records) for k in ['HPBase','energyBase','energyAddon','heatBase','heatAddon','resist1','resist2','resist3']}
 report.append(dict(slot=slot,weight=weight,stats=summary,parts=[dict(id=a['itemID'],name=a['fullName'],power=a['minPowerToHave']) for a in records]))
x['items']=items
# No inventory or progression claim in previous account; this is a deliberate
# replacement of the independent TEST inventory only.
out=encode(b,x);assert parse(out)==x
Path('raid-lab/seed-strong.sol').write_bytes(out)
print(json.dumps({'description':'Synthetic legal max mythic team, not earned/winning-rate model, no actual player data','source_sha256':row['sha256'],'sha256':hashlib.sha256(out).hexdigest(),'team':report},indent=2))
