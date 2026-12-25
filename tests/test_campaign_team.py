"""Offline 2v2/3v3 native campaign adapter: exact guest-only hooks and native battle flow."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g
s=Path('scripts/LocalCampaignTeam.as').read_text()
assert 'story==1?2:story==3?3:0' in s
assert 'dm.areMechsReadyForBattle(n)' in s and 'dm.mechIsOverWeight(ids)>0' in s
assert 'pi.equipped!=slot' in s and 'weight+=pi.weight' in s and 'getOverloadHPPenaltyForWeight(weight)' in s
assert 'dm.singlePlayerM.missionLayouts_regular[loc.difficulty]' in s and 'new M()' in s
assert 'mission.mechsStats=rows' in s and 'mission.mode=mode' in s and 'mission.themeID=loc.themeID' in s
assert 'p.updateMissionData(mission)' in s and 'p.updateCurrentMissionProgress(story,oldProgress=="v"?"r":"c")' in s
assert 'if(cost<0||oldFuel<cost)' in s
sequence=['var rows:Array=stats(dm,n)','p.updateMissionData(mission)','setBattleCredits(oldFuel-cost)','LocalCampaignResume.record(dm)','dm.saveGuestData("local campaign team create")','dm.guestSharedObject.flush()!="flushed"','screen.newMissionCreated()']
assert [s.index(i) for i in sequence]==sorted(s.index(i) for i in sequence)
assert 'dm.battleCreditsManager.setBattleCredits(oldFuel);' in s and 'local campaign team rollback' in s
assert 'root.mechCampaignTeam={version:1' in s and 'rows:packed(p)' in s and 'active:p.missionCurrentMechID' in s
assert 'p.mission_mechStats=rows;p.missionCurrentMechID=s.active;' in s
assert 'missionOriginValuesCreated' in s and 'snapshotEnemies' in s and 'p.mission_damagedEnemies' in s
assert 'dm.addInventoryItem(id,staged,pi.itemID,slot,pi.type' in s and 'dm.battleSubType!="boss"' in s
assert 'LocalCampaignTeam.valid(p)' in Path('scripts/LocalCampaignResume.as').read_text()
def native(path):
 for tag,_,b in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMDataManager' not in classes:continue
  def code(c,m):
   r=g.Reader(abc,bodies[classes[c][m][1]][0]);n=r.many(5)[-1];return abc[r.p:r.p+n]
  return names,code
 raise AssertionError('No native game ABC')
names,code=native(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
_,original=native('raw_assets/bmmClientCC.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
enc=g.enc
def dispatch(op):return b'\x60'+enc(admin)+b'\x25'+enc(op)+b'\xd0\x4f'+enc(admin+2)+b'\x02'
dm=b'\x60'+enc(5509)
handled=dispatch(73)+b'\x47'
second=b'\xd0\x66'+enc(410)+b'\x25\x03'+g.jump(len(handled),0x14)
stories=b'\xd0\x66'+enc(410)+b'\x25\x01'+g.jump(len(second),0x13)+second+handled
guard=dm+b'\x66'+enc(6946)+dm+b'\x66'+enc(7187)+g.jump(len(stories),0x14)+stories
assert code('BMScreenMissionWorldMap','enterMission').startswith(b'\xd0\x30'+guard)
assert original('BMScreenMissionWorldMap','enterMission').count(b'\xd0\x66'+enc(410))==5
assert b'\xd0\x66'+enc(14579) not in original('BMScreenMissionWorldMap','enterMission')
save=code('BMDataManager','saveGuestData');load=code('BMDataManager','loadSharedObjectGuestData')
assert save.count(dispatch(74))==1 and load.count(dispatch(75))==1
for i in range(9117,9123):
 assert b'\x66'+enc(i)+b'\x61'+enc(i) in save
 assert b'\x66'+enc(i)+b'\x61'+enc(i) in load
assert code('BMDataManager','startBattleVsComputer_phase2').count(dispatch(76))==1
# Native battle switch/spawn and team stat settlement are not replaced.
for c,m in [('BMScreenBattle','spawnMech'),('BMScreenMissionBaseMap','battleEnded'),('BMPlayerProfile','missionMechsAlive'),('BMPlayerProfile','getMissionLiveMechID')]:
 assert code(c,m)==original(c,m),(c,m)
# Exact original numbered team assets exist in bundled SymbolClass table;
# generic team symbols do not. Scope and preserve the native layout token.
import struct
classes=set()
for tag,_,b in g.read_swf('raw_assets/generalLibrary.swf')[2]:
 if tag!=76:continue
 n=struct.unpack_from('<H',b,0)[0]; i=2
 for _ in range(n):
  i+=2;j=b.index(b'\0',i);classes.add(b[i:j].decode());i=j+1
prefix='com.supermechs.generalLibrary.mo_'
for count in (2,3):
 for kind in ('tank','jeep','mech','boss'):
  assert prefix+f'{kind}_x{count}' not in classes
  assert prefix+f'{kind}_1_x{count}' in classes
  assert f'"mo_{kind}_x{count}"' in s
assert 'count(dm.myProfile.currentStoryID)!=int(name.charAt(name.length-1))' in s
assert 'dm.raidData.isRaidInProgress()' in s
assert 'library!="general"' in s and '!guest(dm)' in s
q,=[i for i,v in names.items() if v[2]=='localCampaignMapAssetName']
pre=b'\x60'+enc(admin)+b'\xd1\xd2\x46'+enc(q)+b'\x02\xd6'
orig=original('BMExternalAssetsManager','getAsset')
assert code('BMExternalAssetsManager','getAsset')==orig[:2]+pre+orig[2:]
assert code('BMScreenMissionBaseMap','createMapObject')==original('BMScreenMissionBaseMap','createMapObject')
print('Multi-campaign: guest-only 2/3 native map entry, per-slot stats/weight, durable fuel transaction, six progress maps, complete team save/restore, native switch/settlement retained.')
