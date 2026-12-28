"""Fingerprint native preview/creation/save entry points of source candidate."""
import hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
p=Path(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
def code(ref):
 for tag,_,b in g.read_swf(p)[2]:
  if tag!=82:continue
  abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if ref[0] not in classes or ref[1] not in classes[ref[0]]:continue
  r=g.Reader(abc,bodies[classes[ref[0]][ref[1]][1]][0]);n=r.many(5)[-1];return names,abc[r.p:r.p+n]
 raise AssertionError(ref)
names,z=code(('BMMissionDefinitionRepository','getMissionClanBossTickets'))
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
assert z==b'\xd0\x30\x60'+g.enc(admin)+b'\x25\x09\xd1\xd2\xd3\x46'+g.enc(admin+3)+b'\x04\x48'
_,z=code(('BMScreenMissionDifficulty','shouldAddReward'))
assert len(z)==114 and z[46:55]==b'\x26'+b'\x02'*8 and z[55:60]==bytes.fromhex('2714010000')
# Existing native solo create route calls explicit record before save.
_,z=code(('BMScreenMissionWorldMap','enterMission'))
assert b'\x60'+g.enc(admin)+b'\x60'+g.enc(5509)+b'\x4f'+g.enc(admin+14)+b'\x01' in z
# Existing pre- and post-result hooks are intact and route the generated helper.
_,z=code(('BMDataManager','missionCompletedSuccess'))
sym=lambda n:next(i for i,v in names.items() if v[2]==n)
assert z.startswith(b'\xd0\x30\x60'+g.enc(admin)+b'\xd0\xd1\xd2\x4f'+g.enc(sym('localCampaignLootBefore'))+b'\x03')
_,z=code(('BMScreenBattleResult','setPrizes'))
assert b'\x60'+g.enc(admin)+b'\x62\x05\x4f'+g.enc(sym('localCampaignLootStage'))+b'\x01' in z
# The serialization extension is a tail trampoline, not a call after flush.
# Prove all raw fields are populated before op74, and its backward jump
# resumes before the sole native guest flush call.
_,z=code(('BMDataManager','saveGuestData'))
op=b'\x60'+g.enc(admin)+b'\x25'+g.enc(74)+b'\xd0\x4f'+g.enc(admin+2)+b'\x02'
assert z.count(op)==1
at=z.index(op);end=at+len(op);assert z[end]==0x10
resume=end+4+int.from_bytes(z[end+1:end+4],'little',signed=True)
# Need actual branch from original slot to tail.
tail=next(i+4+int.from_bytes(z[i+1:i+4],'little',signed=True) for i in range(len(z)-4)
 if z[i]==0x10 and i+4==resume and i+4+int.from_bytes(z[i+1:i+4],'little',signed=True)>resume)
flush=b'\x46'+g.enc(sym('flush'))+b'\0'
# AVM2 may use callpropvoid or callproperty for native flush.
flush2=b'\x4f'+g.enc(sym('flush'))+b'\0'
positions=[i for i in range(len(z)) if z.startswith(flush,i) or z.startswith(flush2,i)]
assert len(positions)==1 and resume<positions[0]<tail<=at
for field in ('XP','mission_layout','missionID','currentMissionSlot','missionsCompleted','currentStoryID','currentMissionMode','mapProgress','mapProgressHard','mapProgressInsane','mapProgress1Normal','mapProgress1Hard','mapProgress1Insane','mapProgress3Normal','mapProgress3Hard','mapProgress3Insane'):
 positions=[i for k,v in names.items() if v[2]==field for i in range(len(z)) if z.startswith(b'\x61'+g.enc(k),i)]
 assert positions and any(i<resume or tail<=i<at for i in positions),field
# Source entry links in actual generated MechAdmin and campaign transaction.
gen=Path('flex/admin/MechAdmin.as').read_text();team=Path('scripts/LocalCampaignTeam.as').read_text();loot=Path('scripts/LocalCampaignLoot.as').read_text()
assert 'LocalTitanTicketBridge.beginCreated(dm)' in gen and 'LocalTitanTicketBridge.beforeNativeSave(menu)' in gen
assert 'LocalTitanTicketBridge.preview(titanData,story,location,mode)' in gen
assert team.index('LocalTitanTicketBridge.beginCreated(dm)')<team.index('dm.saveGuestData("local campaign team create")')
assert team.index('LocalTitanTicketBridge.restore(dm,oldTitan)')<team.index('dm.saveGuestData("local campaign team rollback")')
assert loot.index('LocalTitanTicketBridge.stageWin(dm,mark,reward);')>loot.index('p.getCurrentMissionProgress(mark.story)=="v"')
print('PASS exact native dispatch, preview guard, 16 serialized fields before op74 then native flush, team rollback, genuine XP delta; SWF SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
