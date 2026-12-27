"""Decode the compiled native AVM2 object literals, not just generated AS3.

The compiler stores static CDF tables as pushint/pushshort/pushstring,
newarray and newobject. Read the actual bytecode in OfflineCatalog's class
initializer and verify every integer threshold against the model.
"""
import struct,sys
from pathlib import Path
sys.path[:0]=['scripts','tools']
import local_campaign as g
import loot_balance_model as m
from offline_catalog import catalog
def pools(abc):
 r=g.Reader(abc,4)
 ints=[0]+r.many(max(0,r.u()-1))
 uints=[0]+r.many(max(0,r.u()-1))
 nd=max(0,r.u()-1)
 doubles=[0.]+[struct.unpack_from('<d',abc,r.p+8*i)[0] for i in range(nd)]
 r.p+=8*nd
 strings=['']
 for _ in range(max(0,r.u()-1)):
  n=r.u();strings.append(abc[r.p:r.p+n].decode('utf-8'));r.p+=n
 return ints,uints,doubles,strings
def object_literal(code,offset,stop,cp):
 ints,uints,doubles,strings=cp
 r=g.Reader(code,offset);stack=[]
 while r.p<stop:
  op=r.byte()
  if op==0x24:
   v=r.byte();stack.append(v if v<128 else v-256)
  elif op==0x25:
   v=r.u()&65535;stack.append(v if v<32768 else v-65536)
  elif op==0x2d:stack.append(ints[r.u()])
  elif op==0x2e:stack.append(uints[r.u()])
  elif op==0x2f:stack.append(doubles[r.u()])
  elif op==0x2c:stack.append(strings[r.u()])
  elif op in (0x56,0x55):
   n=r.u()*(2 if op==0x55 else 1);assert n<=len(stack)
   v=stack[-n:] if n else []
   if n:del stack[-n:]
   if op==0x56:stack.append(v)
   else:stack.append(dict(zip(v[::2],v[1::2])))
  else:raise ValueError(('unexpected literal opcode',hex(op),r.p))
 assert r.p==stop and len(stack)==1 and isinstance(stack[0],dict)
 return stack[0]
rows=catalog()[0];expected={'LOOT_WEIGHTS':m.runtime_tables(rows),'FACTORY_WEIGHTS':m.factory_runtime_tables(rows)}
found={}
for tag,_,b in g.read_swf(sys.argv[1])[2]:
 if tag!=82:continue
 abc=b[b.index(b'\0',4)+1:]
 if b'OfflineCatalog' not in abc or b'LOOT_WEIGHTS' not in abc:continue
 names,classes,bodies=g.parse(abc);cp=pools(abc)
 for field,model in expected.items():
  ids=[i for i,v in names.items() if v[2]==field]
  assert len(ids)==1
  needle=b'\x68'+g.enc(ids[0])  # initproperty
  # The compiler preserves literal insertion order (verified by parsing,
  # not relying on numeric constant positions or a specific method index).
  first_key=list(model)[0];keyid=cp[3].index(first_key)
  marker=b'\x2c'+g.enc(keyid)
  for method,(st,e,h) in bodies.items():
   r=g.Reader(abc,st);r.many(4);n=r.u();code=abc[r.p:r.p+n]
   stop=code.find(needle)
   if stop<0:continue
   offsets=[];p=code.find(marker)
   while 0<=p<stop:offsets.append(p);p=code.find(marker,p+1)
   for p in offsets:
    try:v=object_literal(code,p,stop,cp)
    except (ValueError,AssertionError,IndexError,TypeError):continue
    if v.keys()==model.keys():
     assert v==model,field
     found[field]=v
     break
   if field in found:break
assert set(found)==set(expected),set(found)
n=sum(len(table)//2 for mapping in found.values() for table in mapping.values())
print('PASS: decoded compiled native LOOT_WEIGHTS and FACTORY_WEIGHTS;',len(found['LOOT_WEIGHTS']),'box tier pools,',len(found['FACTORY_WEIGHTS']),'factory recipes,',n,'exact CDF buckets bytecode vs model.')
