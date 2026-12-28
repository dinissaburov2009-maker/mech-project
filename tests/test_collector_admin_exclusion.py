"""Scope proof of actual Collector code after Admin/News merge; not Android execution."""
from pathlib import Path
import re,sys,tempfile,subprocess
root=Path('scripts/LocalDailyQuests.as').read_text();a=Path('scripts/AdminUI.as').read_text();b=Path('scripts/LocalAdminBuildLibrary.as').read_text();q=Path('scripts/fix_admin.py').read_text()
def extract(s,n):
 m=re.search(r'function '+n+r'\((.*?)\)\s*:\s*\w+\s*\{',s,re.S);assert m,n
 i=m.end();depth=1;j=i
 while depth:
  depth+=(s[j]=='{')-(s[j]=='}');j+=1
 return m.group(1),s[i:j-1]
# Translate the actual simple pure AS methods, not a second hand-coded model.
code=''
for n in ('finiteWhole','check','adminOffset','stageAdminGrant','collectorDelta'):
 args,body=extract(root,n);args=re.sub(r':\w+','',args);body=re.sub(r':\w+(?=[,;=])','',body);body=body.replace(':*=', '=');body=body.replace('raw is Number','typeof raw==="number"');code+='function '+n+'('+args+'){'+body+'}\n'
code+='''\nconst assert=require('node:assert/strict');let checks=0;
for(let raw=1;raw<=50;raw++)for(let earned=0;earned<=50;earned++)for(let grant=0;grant<=20;grant++)for(let prior of [0,19]){const r={mechDailyAdminOffset:prior};stageAdminGrant(r,grant);assert.equal(adminOffset(r),prior+grant);assert.equal(collectorDelta(raw,raw+earned+grant,prior,adminOffset(r)),earned);checks+=2;}
for(const x of [NaN,Infinity,-1,1.1,4294967296]){assert.equal(collectorDelta(x,2,0,0),0);assert.equal(collectorDelta(1,x,0,0),0);assert.equal(collectorDelta(1,2,x,0),0);assert.equal(collectorDelta(1,2,0,x),0);checks+=4;}
assert.equal(collectorDelta(100,50,5,5),0);assert.equal(collectorDelta(5,100,10,5),0);assert.equal(collectorDelta(1,3,0,20),0);assert.equal(adminOffset({}),0);assert.throws(()=>adminOffset({mechDailyAdminOffset:'5'}));assert.throws(()=>stageAdminGrant({mechDailyAdminOffset:4294967295},1));checks+=6;console.log('Collector actual pure helper translated checks',checks);'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'collector.js';p.write_text(code);subprocess.run(['node',str(p)],check=True)
_,give=extract(a,'give');_,load=extract(b,'load')
for src,marker in [(give,'saveLocal(dm,"admin");'),(load,'r.items=holder.items.concat();')]:
 assert src.index('stageAdminGrant')<src.index(marker)<src.index('catch(e:Error)')
 assert 'delete ' in src and 'priorOffset' in src and 'oldCounter' in src
assert 'if(count)LocalDailyQuests.stageAdminGrant(r,count)' in load
assert load.index('doesMechHaveInvalidHPDueToOverload')<load.index('stageAdminGrant')
assert 'LocalDailyQuests.collectorDelta(Number(d.lastItems),items,oldAdminOffset,adminItems)' in q and 'd.lastItems=items; d.lastAdminOffset=adminItems' in q
assert 'd.items+=Math.max(0,items-d.lastItems)' not in q
if len(sys.argv)>1:
 import runpy
 base=runpy.run_path('tests/test_quest_loader_dispatch.py');compiled=base['compiled'];g=base['g']
 for cls,method,name,argc in [('MechAdmin','give','stageAdminGrant',2),('LocalAdminBuildLibrary','load','stageAdminGrant',2),('MechAdmin','quests','collectorDelta',4)]:
  names,body=compiled(sys.argv[1],cls,method);ids=[i for i,v in names.items() if v[2]==name];assert ids,(cls,method,name)
  assert sum(body.count(bytes([op])+g.enc(i)+bytes([argc])) for i in ids for op in [0x46,0x4f])==1,(cls,method,name)
 print('Exact compiled live Give/build load/daily mirror calls present; no Android runtime assertion')
