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
# Exact spawn patch: only use the scoped campaign recognition getter;
# the native slot assignment, Raid check and every other opcode remain intact.
for owner,method,extra in [('BMScreenBattle','spawnMech',8),('BMScreenBattle','initPlayerData',5),('BMScreenVS','createMyMech',2)]:
    base=original(owner,method)
    prefix=b'\x60'+enc(admin)+b'\x63'+enc(extra)
    old_receiver=b'\x60'+enc(1294)+b'\x66'+enc(17615)
    new_receiver=b'\x62'+enc(extra)+b'\x02'+b'\x66'+enc(17615)
    assert base.count(old_receiver)==1 and len(old_receiver)==len(new_receiver)
    expected=base[:2]+prefix+base[2:].replace(old_receiver,new_receiver,1)
    if method=='initPlayerData':
        ap,=[i for i,v in names.items() if v[2]=='localRankedInitialPveAP']
        old_ap=bytes.fromhex('60852b66ef38');new_ap=b'\x62'+enc(extra)+b'\x66'+enc(ap)
        assert expected.count(old_ap)==1 and len(old_ap)==len(new_ap)
        expected=expected.replace(old_ap,new_ap,1)
    assert code(owner,method)==expected
ui=Path('scripts/fix_admin_ui.py').read_text()
assert 'public static function get isCampaign():Boolean' in ui and 'if(nativeResolver.isCampaign)return true;' in ui
assert 'return LocalCampaignTeam.isMissionBattle(' in ui
assert 'public static function isMissionBattle(dm:Object):Boolean' in s
assert 'dm.battleType!="mission"||dm.myProfile.missionID<=0||dm.raidData.isRaidInProgress()' in s
assert 'return n>1&&n==dm.battleMechsPerPlayer;' in s
for c,m in [('BMScreenMissionBaseMap','battleEnded'),('BMPlayerProfile','missionMechsAlive'),('BMPlayerProfile','getMissionLiveMechID')]:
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

# Visual-source-backed 3v3 third-slot approximation. Only ordinary local
# mech encounters are affected; no claim about exact first/second rosters.
assert 'sourceSlot:int=1' in s and 'sourceSlot<1||sourceSlot>=slot' in s
assert 'if(pi.equipped!=sourceSlot)continue;' in s
assert 'if(dm.myProfile.currentStoryID!=3||slot!=3)return false;' in s
assert 'if(dm.battleSubType!="mech")return copyExtra(dm,id,slot);' in s
assert 'if(!loc||loc.bossID' in s
assert 'return copyExtra(dm,id,slot,sourceSlot)||copyExtra(dm,id,slot,3-sourceSlot);' in s
assert 'return (chapter==3&&(main?(number==5||number==7):number==1))||' in s
assert '(chapter==4&&(main?number==6:number==3))||' in s
assert '(chapter==5&&!main&&number==2);' in s
# Resolve the six guide exceptions against the original native chapter/side
# display numbering (not global slot or arbitrary name offsets).
import re
from collections import Counter
manager=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text(encoding='utf-8')
world=manager.split('_loc2_.push(["RAMBOY"',1)[1]
world=world.split('private function createWorldMapMissionLocationData',1)[0]
counts=Counter()
observed=set()
exception_bosses=set()
expected={(3,True,5),(3,True,7),(3,False,1),(4,True,6),(4,False,3),(5,False,2)}
chapter=1
for line in world.splitlines():
    m=re.match(r'\s*_loc5_ = (\d+);',line)
    if m:chapter=int(m[1])
    match=re.search(r'this\.createWorldMapMissionLocationData\((.*?)\);',line)
    if not match:continue
    args=match[1].split(',')
    main=len(args)<4 or args[3].strip()=='true'
    counts[chapter,main]+=1
    key=(chapter,main,counts[chapter,main])
    if key in expected:
        if 'SUB_TYPE_MISSION_BOSS' in line: exception_bosses.add(key)
        observed.add(key)
assert observed==expected and exception_bosses=={(3,True,7)}
print('3v3 third-slot evidence: six documented exceptions resolve (one boss, left untouched); validated source-slot copying is scoped to new local mech encounters.')

# First-clear finish recovery only restores the native UI if its announcement
# stalled; the actual native finisher and reward settlement are unchanged.
finish_src=Path('scripts/LocalCampaignFinish.as').read_text()
assert 'dm.battleType!="mission"||dm.battleSubType!="boss"' in finish_src
assert 'p.getCurrentMissionProgress(story)!="c"' in finish_src
assert '!b.isWaitingForFinishMove()' in finish_src and 'opponent.HP<=0' in finish_src
assert 'dm.raidData.isRaidInProgress()||LocalArenaMatch.active' in finish_src
assert 'bottom.getButtonByName("finish",1)' in finish_src and 'b.showFinishMovesInterface();' in finish_src
assert 'pending.battle===b){status="chosen";stop();}' in finish_src and 't.tries>=3' in finish_src
assert 'destroyDefendingMech(' not in finish_src and 'finishBattleVSComputer' not in finish_src
for method,op in [('activateFinishBackgroundDarkness',115),('activateFinishMove',116)]:
 base=original('BMScreenBattle',method)
 assert code('BMScreenBattle',method)==base[:2]+dispatch(op)+base[2:]
for c,m in [('BMScreenBattle','setAllowFinishMoves'),('BMScreenBattle','showFinishMovesInterface'),('BMScreenBattleInterfaceTop','finishMoveTextAnimationDone')]:
 assert code(c,m)==original(c,m),(c,m)
print('Scoped local first-clear boss FINISH UI recovery; native announcement, choice and settlement methods preserved.')
# The earlier native view boundary is read-only and defers until native wait.
base=original('BMMechView','activateDefeated')
assert code('BMMechView','activateDefeated')==base[:2]+dispatch(117)+base[2:]
f=Path('scripts/LocalCampaignFinish.as').read_text()
assert 'opponent.mechView!==view' in f and 'if(eligible(d,current))arm(current)' in f
assert 'button.buttonCore.isButtonEnabled()' in f and 'tokenMatches(selected,d,current)' in f
assert 'function diagnostic():String' in f

# Final build removes the LAB-only visible diagnostic without changing the tested guard.
assert "LocalCampaignFinish.diagnostic()" not in Path("scripts/AdminErrors.as").read_text()
