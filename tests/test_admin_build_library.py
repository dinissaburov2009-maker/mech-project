"""Static source/compiled entrypoint plus reference inventory transaction audit.
No claim of Android runtime until a device executes the UI and save/restore.
"""
from pathlib import Path
import sys, copy
sys.path[:0]=[str(Path('tools').resolve())]
import local_campaign as g
s=Path('scripts/LocalAdminBuildLibrary.as').read_text(); ui=Path('scripts/AdminUI.as').read_text()
for a in ['function snapshot','function add','function rename','function remove','function replace','function plan','function load','function ghost','MAX:int=60','row.unknown is Array','p.equipped!=(pass==0?slot:0)','taken[String(found.playerItemID)]=true','count&&!grantMissing','holder.items.length=oldLength','holder.playerItemIDCounter=oldCounter','r.items=oldItems','getSlotName()','updateMechStructure(dm.LOCAL_PLAYER_ID,slot)','holder.updateMechsWeight()','r.items=holder.items.concat()','LocalArenaGhost.validate']:
 assert a in s,a
assert s.count('dm.addPlayerItemDataToInventory(')==1
# Pattern IDs are exact original SymbolClass entries, not inferred from screenshot.
patterns=[500,501,502,510,511,520,521,522,530,531,540,541]
assert '['+','.join(map(str,patterns))+'].indexOf(color)>=0' in Path('scripts/LocalArenaGhost.as').read_text()
symbols=b''.join(data for tag,_,data in g.read_swf('raw_assets/generalLibraryExt.swf')[2] if tag==76)
for pattern in patterns:assert ('ColorPattern'+str(pattern)).encode() in symbols

assert 'if(clean.unknown.length)' in s and 'clean.unknown.length' in s
for a in ['"Сборки"','LocalAdminBuildLibrary.snapshot','LocalAdminBuildLibrary.add','LocalAdminBuildLibrary.rename','LocalAdminBuildLibrary.remove','LocalAdminBuildLibrary.replace','LocalAdminBuildLibrary.parse','LocalAdminBuildLibrary.load(dm,row,buildSlot,false)','LocalAdminBuildLibrary.load(dm,row,buildSlot,true)','LocalArenaMatch.beginGhost','buildConfirm!="delete"','buildConfirm!="grant"','buildConfirm!="replace"']:
 assert a in ui,a
# Model exact copies with duplicate item ID but separate player IDs.
def plan(rows, parts, target):
 taken=set(); reused=[]; missing=[]
 for x in parts:
  found=next((r for equipped in [target,0] for r in rows if r['equipped']==equipped and r['id'] not in taken and (r['item'],r['power'],r['color'])==x['data']),None)
  if found:taken.add(found['id']); reused.append((x,found))
  else:missing.append(x)
 return reused,missing
rows=[dict(id=1,item=10,power=5,color=3,equipped=1,slot='sideWeapon2'),dict(id=2,item=10,power=5,color=3,equipped=2,slot='sideWeapon1'),dict(id=3,item=10,power=5,color=3,equipped=0,slot=''),dict(id=4,item=99,power=0,color=0,equipped=1,slot='leg')]
parts=[dict(slot='sideWeapon1',data=(10,5,3)),dict(slot='sideWeapon2',data=(10,5,3)),dict(slot='sideWeapon3',data=(10,5,3))]
base=copy.deepcopy(rows); reused,missing=plan(rows,parts,1)
assert [r['id'] for _,r in reused]==[1,3] and len(missing)==1 and rows==base
# Exact duplicate demand cannot consume equipped other-mech copy or invent a grant.
assert not any(r['id']==2 for _,r in reused)
for explicit in [False,True]:
 data=copy.deepcopy(rows); used,miss=plan(data,parts,1)
 if miss and not explicit:assert data==base;continue
 for r in data:
  if r['equipped']==1:r['equipped']=0;r['slot']=''
 for x,r in used:r['equipped']=1;r['slot']=x['slot']
 for x in miss:
  item,power,color=x['data'];data.append(dict(id=5,item=item,power=power,color=color,equipped=1,slot=x['slot']))
 assert len(data)==5 and data[1]==base[1] and data[3]['equipped']==0
 assert plan(data,parts,1)[1]==[] # repeated load adds no copies
 assert {r['slot'] for r in data if r['equipped']==1}=={p['slot'] for p in parts}
# Exact screenshot observations resolve against native catalog; unknown power/paint is not inferred.
sys.path.insert(0,str(Path('scripts').resolve()))
from build_photo_import import convert
mock=[dict(type='drone',fullName='Tonto',specialStatus=10,displayLevel=1,itemID=40333,minPowerToHave=0,powerToUpgrade=525180)]
photo=convert({'name':'Photo','observations':[{'slot':'drone','name':'Tonto','rarity':'divine','level':1,'power':0,'color':0},{'slot':'torso','note':'Image obscured'}]},mock)
assert photo['parts'][0]['item']==40333 and photo['unknown']==[{'slot':'torso','note':'Image obscured'}]
photo=convert({'name':'Photo','observations':[{'slot':'drone','name':'Tonto','rarity':10,'level':1}]},mock)
assert not photo['parts'] and '40333' in photo['unknown'][0]['note']
# Geometry: fifth tab and library controls in 800x480; body ends y445.
def no_overlap(rs):
 for i,(x,y,w,h) in enumerate(rs):
  assert 0<=x and 0<=y and x+w<=800 and y+h<=445,(x,y,w,h)
  for X,Y,W,H in rs[i+1:]: assert x+w<=X or X+W<=x or y+h<=Y or Y+H<=y,(x,y,w,h,X,Y,W,H)
header=[(12+i*132,9,124,34) for i in range(5)]+[(670,9,118,34)]
no_overlap(header+[(20,56,460,27),(550,52,76,30),(637,55,70,26),(726,52,54,30)]+[(20,92+i*42,214,37) for i in range(5)]+[(20,309,53,32),(82,314,96,24),(181,309,53,32),(260,93,520,27),(260,128,250,36),(534,128,246,36),(260,178,520,25),(260,205,520,40),(260,250,250,42),(534,250,246,42),(260,302,250,42),(534,302,246,42),(260,354,250,42),(20,411,757,21)])
no_overlap(header+[(20,56,760,28),(20,86,760,21),(20,110,760,207),(20,327,133,38),(161,327,133,38),(302,327,144,38),(454,327,144,38),(606,327,144,38),(20,380,760,22)])
if len(sys.argv)>1:
 found=False
 for t,w,d in g.read_swf(sys.argv[1])[2]:
  if t!=82:continue
  a=d[d.index(b'\0',4)+1:]; names,classes,bodies=g.parse(a)
  if 'LocalAdminBuildLibrary' not in classes:continue
  found=True
  for required in ['snapshot','add','rename','remove','replace','plan','load','ghost','validate','parse']:
   assert any(v[2]==required for v in names.values()),required
  for required in ['builds','buildSelected','battleBuild','buildRowButton','pendingGhost']:
   assert required in classes['MechAdmin'],required
 assert found,'missing compiled local library'
print('PASS: named build library, strict photo draft import, exact slot/paint/Power, one-copy reuse, grant guard, rollback, practice entrypoint and layout reference.')
