"""Verify native compiled map pilot dispatch without activating it in normal build."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g

def methods(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMDataManager' not in classes:continue
        def body(c,m):
            at,end,_=bodies[classes[c][m][1]];r=g.Reader(abc,at);size=r.many(5)[-1];return abc[r.p:r.p+size]
        return names,body
    raise AssertionError('No native game ABC')
_,old=methods('raw_assets/bmmClientCC.swf')
names,body=methods(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
def helper(n,args=b'',argc=0):
    q,=[i for i,v in names.items() if v[2]==n]
    return b'\x60'+g.enc(admin)+args+b'\x46'+g.enc(q)+g.enc(argc)
def jump_target(code,i):return i+4+int.from_bytes(code[i+1:i+4],'little',signed=True)
team=helper('localRaidMapTeam',b'\xd0',1)+b'\x2a'+g.jump(1,0x12)+b'\x48\x29'
assert body('BMDataManager','getCurrentMissionMechsPerPlayer')==b'\xd0\x30'+team+old('BMDataManager','getCurrentMissionMechsPerPlayer')[2:]
old_boss=bytes.fromhex('d066ea3620ab');off=old('BMDataManager','startBattleVsComputer_phase2').index(old_boss)
p2=body('BMDataManager','startBattleVsComputer_phase2');assert p2[off]==0x10 and p2[off+4]==9 and p2[off+len(old_boss)]==0x12
at=jump_target(p2,off);boss=helper('localRaidMapBossLegacy',b'\xd0',1);assert p2[at:at+len(boss)]==boss
assert p2[at+len(boss):at+len(boss)+len(old_boss)]==b'\x02'*len(old_boss)
assert jump_target(p2,at+len(boss)+len(old_boss))==off+4
local=helper('localRaidMapActive')+g.jump(3,0x12)+b'\x27\x63\x05'
assert body('BMSinglePlayerManager','startBattle_phase1')==b'\xd0\x30'+local+old('BMSinglePlayerManager','startBattle_phase1')[2:]
recommend=helper('localRaidMapActive')+g.jump(3,0x12)+b'\x24\xff\x48'
assert body('BMScreenMissionBaseMap','getNextMissionRecommendationSlot').startswith(b'\xd0\x30'+recommend)
win=helper('localRaidMapWin',b'\xd0',1);done=body('BMScreenMissionBaseMap','missionCompletedHandler')
assert done[732:732+len(win)]==win and done[732+len(win)]==0x11 and jump_target(done,732+len(win))==1015
src=Path('scripts/fix_admin_ui.py').read_text();p=Path('scripts/LocalRaidPanel.as').read_text();s=Path('scripts/LocalRaidMapSession.as').read_text()
assert 'os.environ.get("MECH_RAID_MAP_LAB")=="1" else "false"' in src
assert 'if(MAP_PILOT){LocalRaidMapPilot.open(screen,prepared);return;}' in p and 'LocalRaidMapSession.releaseAfterNativeClear(dm)' in p
assert 'LocalRaidMapSession.battleResult' in src and 'LocalRaidMapPilot.abort(menu)' in src
assert 'screen.finishBattleVSComputerSuccess(0,0,0,0,null,dm.myProfile.ladderProgress,null)' in s
print('PASS native team, boss-null fallback, local-request argument, terminal campaign payout bypass and no next-mission route, default false LAB entry; native normal fallbacks retained.')
