"""Tutorial factory bridge: exact source/native insertion and save/cold model.

Model-only state assertions do not claim Android execution.
"""
from copy import deepcopy
import csv, json, math, sys, zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
P=Path('scripts/LocalBase.as').read_text();H=Path('scripts/fix_admin_ui.py').read_text()
fn=P[P.index('public static function captureTutorial'):P.index('private static function init(')]
assert 'dm.player1PlayerID!=dm.LOCAL_PLAYER_ID' in fn and '(dm.gameType!=1&&dm.gameType!=2)' in fn
assert 'dm.myProfile.tutorialLevel!=8' in fn and 'root.profile.tutorialLevel!=7' in fn
assert 'f.itemFactoryItemsInQueue!=0' in fn and 'f.itemFactoryItemTypeInQueue!=1' in fn
assert 'next[1].lastCollectTime>now' in fn and 'if(count!=2' in fn
assert 'next[2]={type:3,level:1,upgradeFinishTime:f.upgradeFinishTime,queueFinishTime:f.itemFactoryQueueFinishTime,' in fn
assert fn.index('var encoded:String=JSON.stringify(wire)') < fn.index('root.mechBaseSnapshot=encoded') < fn.index('slots=next')
for forbidden in ('saveGuestData(', 'flush(', '.gold=', '.gold-=', '.tokens=', 'addPlayerItemDataToInventory(', 'mirror('):
 assert forbidden not in fn,forbidden
assert 'op==124' in H and 'dispatch(124,0),before=True' in H
n=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti')
screen=(n/'screens/baseBuilding/BMScreenBaseBuildingMain.as').read_text();t=(n/'managers/BMTutorialManager.as').read_text();helper=(n/'managers/basebuilding/BMBaseBuildingTutorialHelper.as').read_text()
assert 'TUTORIAL_LEVEL_SHOP1:uint = 7' in t and 'TUTORIAL_LEVEL_MECH4:uint = 8' in t
assert screen.index('notifySkipQueueWithTokensSucceeded(BMBaseBuildingTutorialHelper.getTutorialBaseBuildingStateDataAfterSkippingProductionQueue()') < screen.index('tutorialM.setTutorialLevel(BMTutorialManager.TUTORIAL_LEVEL_SHOP1 + 1)')
assert 'dataM.saveGuestData("setTutorialLevel");' in t
assert '_loc1_[2].queueFinishTime = dataM.currentTime - 5;' in helper and '_loc1_[2].itemsInQueue = 0;' in helper
# Compare exact native method to generated method: only the safe tail bridge
# at the original final save call, all other bytecode unchanged.
def definitions(path):
 for tag,_,data in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMTutorialManager' in classes:
   def body(owner,m):
    start,end,header=bodies[classes[owner][m][1]];r=g.Reader(abc,start);size=r.many(5)[-1];return abc[r.p:r.p+size]
   return names,body
 raise AssertionError('No game ABC')
_,orig=definitions('raw_assets/bmmClientCC.swf')
names,current=definitions(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
old=orig('BMTutorialManager','setTutorialLevel');save=bytes.fromhex('60852b2ca3454fd53a01')
assert old.count(save)==1 and old.endswith(save+b'\x47')
# MechAdmin.localBase(124, this), same bridge as existing other routes.
call=b'\x60'+g.enc(admin)+b'\x24\x7c\xd0\x4f'+g.enc(admin+2)+b'\x02'
at=old.index(save)
assert current('BMTutorialManager','setTutorialLevel')==g.extend_at(old,at,at+len(save),call,before=True)
# Prices/times in live original captures and all recipe audit rows match.
original=json.loads(Path('original_server_data.json').read_text(encoding='utf-8-sig'))
with zipfile.ZipFile('reports/capture.zip') as z:captured=json.loads(z.read('original_capture_clean.json').decode('utf-8-sig'))['initial']['general']['baseBuildingDB']
assert original['baseBuildingDB']==captured
rows=captured['structures']['3']; audit=list(csv.DictReader(Path('data/factory_recipe_audit.csv').open(encoding='utf-8-sig')))
assert len(rows)==len(audit)==20
for i,(r,a) in enumerate(zip(rows,audit),1):
 assert int(a['level'])==r['visualID']==i
 assert (r['productionPrice'],r['productionSeconds'],r['upgradeCost'],r['upgradeSeconds'])==tuple(int(a[x]) for x in ('price_gold','production_seconds','build_or_upgrade_gold','build_or_upgrade_seconds'))
assert rows[0]['productionPrice']==1000 and rows[0]['productionSeconds']==900
assert rows[-1]['productionPrice']==400000 and rows[-1]['productionSeconds']==259200
# Native tutorial intentionally has different cost than live records; don't
# alter either. First two authored cards are native, not extra local rewards.
assert '"productionPrice":2500' in helper and '"productionSeconds":900' in helper
# Deterministic independent mirror of positive completion, no-op/reject cases,
# economic atomicity and real-time deadline rebasing on cold start.
def shift(data,delta):
 for v in data.values():
  for key in ('lastCollectTime','upgradeFinishTime','queueFinishTime'):
   if v.get(key,0)>0:v[key]+=delta
 return data
now=4000;wall=1798420000;offset=wall-now
hq={'type':1,'level':1,'upgradeFinishTime':0}
mine={'type':2,'level':1,'upgradeFinishTime':0,'lastCollectTime':now-800}
factory={'type':3,'level':1,'upgradeFinishTime':now-5,'queueFinishTime':now-5,'itemsInQueue':0,'itemTypeInQueue':1}
state={'0':hq,'1':mine,'2':factory}
base={'0':hq,'1':mine}
def wire(data):return json.dumps(shift(deepcopy(data),offset),sort_keys=True)
def capture(root,state,old=7,new=8,game=1,local=True):
 # Mirrors guards; the native writer follows only when tutorial level changed.
 if not local or game not in (1,2) or new!=8 or old!=7:return False
 if set(state)!=set('012'):return False
 h,m,f=(state[k] for k in '012')
 if not(h['type']==1 and h['level']==1 and h['upgradeFinishTime']==0 and m['type']==2 and m['level']==1 and m['upgradeFinishTime']==0 and m['lastCollectTime']<=now and f['type']==3 and f['level']==1 and f['upgradeFinishTime']<=now and f['queueFinishTime']<=now and f['itemsInQueue']==0 and f['itemTypeInQueue']==1):return False
 if 'mechBaseSnapshot' in root:
  try:
   if not isinstance(root['mechBaseSnapshot'],str):return False
   next=json.loads(root['mechBaseSnapshot'])
   if set(next)!=set('01') or next['0']!=hq or next['1']['type']!=2 or next['1']['level']!=1 or next['1']['upgradeFinishTime']!=0 or not isinstance(next['1']['lastCollectTime'],(int,float)) or not math.isfinite(next['1']['lastCollectTime']):return False
   shift(next,-offset)
   if not 0<=next['1']['lastCollectTime']<=now:return False
  except (TypeError,KeyError,ValueError):return False
 else: next={k:deepcopy(state[k]) for k in '01'}
 next['2']=deepcopy(state['2']);root['mechBaseSnapshot']=wire(next);return True
checks=0
for game in (1,2):
 for existing in (True,False):
  for lapse in (0,1,30,3600,86400):
   root={'profile':{'tutorialLevel':7,'gold':100,'tokens':9},'items':[{'itemID':19295},{'itemID':9805}],'other':{'rank':25}}
   if existing:root['mechBaseSnapshot']=wire(base)
   saved=deepcopy(root);assert capture(root,state,game=game)
   for k in ('profile','items','other'):assert root[k]==saved[k]
   # Native save commits same root after setting stage8. Nickname and later
   # stage writes retain root field because clear-before-save was removed.
   root['profile']['tutorialLevel']=8;root['profile']['playerName']='Test Guest';root['profile']['tutorialLevel']=114
   # Native loadSharedObjectGuestData sets currentTime to wall epoch.
   cold_now=wall+lapse; cold=json.loads(root['mechBaseSnapshot'])
   assert cold['2']['level']==1 and cold['2']['type']==3 and cold['2']['itemsInQueue']==0
   assert cold['2']['upgradeFinishTime']<=cold_now and cold_now-cold['1']['lastCollectTime']==800+lapse
   prior=deepcopy(root);assert not capture(root,state,old=114);assert prior==root;checks+=1
root0={'profile':{'gold':100,'tokens':9},'items':[1,2],'mechBaseSnapshot':wire(base)}
for old,new,game,local in [(6,8,1,True),(7,7,1,True),(7,9,1,True),(7,8,0,True),(7,8,1,False)]:
 root=deepcopy(root0);assert not capture(root,state,old,new,game,local);assert root==root0;checks+=1
for key,val in [('itemsInQueue',1),('itemTypeInQueue',2),('upgradeFinishTime',now+1),('queueFinishTime',now+1),('level',2),('type',2)]:
 root=deepcopy(root0);s=deepcopy(state);s['2'][key]=val;assert not capture(root,s);assert root==root0;checks+=1
for saved in (wire(state),wire({'0':{**hq,'level':2},'1':mine}),wire({'0':hq,'1':mine,'3':mine}),'{not-json',None,''):
 root={**deepcopy(root0),'mechBaseSnapshot':saved};before=deepcopy(root);assert not capture(root,state);assert root==before;checks+=1
print(f'Factory tutorial exact native save bridge, all 20 captured recipe rows, {checks} save/rebase/refusal model cases passed.')
