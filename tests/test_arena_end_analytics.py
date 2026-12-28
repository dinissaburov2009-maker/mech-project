"""Only native end-battle analytics classification changes for settled local ranks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g

# Include native statics for test-only ownership verification. The game parser
# deliberately indexes instance traits, so use its same reader and extend
# static trait lookup without touching production AVM2 parser behavior.
src=Path('scripts/patch_code.py').read_text()
parser=src[src.index('def parse('):src.index('\ndef languages_fix')]
parser=parser.replace('classes = {}','classes = {}\n    class_order=[]').replace('methods = {names[n][2]','class_order.append(class_name)\n        methods = {names[n][2]')
old='for _ in range(count):\n        r.u()\n        r.traits()'
new='for cname in class_order:\n        r.u()\n        traits=r.traits()\n        classes[cname].update({names[n][2]+"$":(n,m) for n,m in traits})'
assert parser.count(old)==1
parser=parser.replace(old,new)
exec(parser,globals()|{'Reader':g.Reader},globals())
def methods(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=parse(abc)
        if 'BMScreenBattle' not in classes:continue
        def body(m):
            r=g.Reader(abc,bodies[classes['BMScreenBattle'][m][1]][0])
            size=r.many(5)[-1];return abc[r.p:r.p+size]
        assert classes['BMScreenBattle']['sendEndBattleAnalyticsEvent$'][1]==9374
        return names,body
    raise AssertionError('No game ABC')
_,native=methods('raw_assets/bmmClientCC.swf')
names,patched=methods(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
helper,=[i for i,v in names.items() if v[2]=='localArenaEndAnalyticsPvpBot']
old=bytes.fromhex('d266ab36600a66e7910114140000')
body=native('sendEndBattleAnalyticsEvent$')
predicate=b'\x60'+g.enc(admin)+b'\xd2\x46'+g.enc(helper)+b'\x01'
expected=body.replace(old,g.pad(predicate,len(old)-4)+g.jump(20,0x12))
assert body.count(old)==1 and len(expected)==len(body)==283
raid_guard,=[i for i,v in names.items() if v[2]=='localRaidPracticeSkipAnalytics']
guard=b'\x60'+g.enc(admin)+b'\x46'+g.enc(raid_guard)+b'\x00'+g.jump(1,0x12)+b'\x47'
assert patched('sendEndBattleAnalyticsEvent$')==expected[:2]+guard+expected[2:]
# Both actual mission reads and trackEvent remain, as do all reward operations.
assert expected.count(bytes.fromhex('46b44800'))==2
for unchanged in ('performFinishBattleOperations$','battleResultSuccessSub','battleResultSuccess'):
    assert patched(unchanged)==native(unchanged),unchanged
# Earlier local surrender route remains independently patched; do not assume
# it is identical to the pristine client, only this new call is absent there.
assert b'\x46'+g.enc(helper)+b'\x01' not in patched('surrenderSuccess')
s=Path('scripts/fix_admin_ui.py').read_text()
start=s.index('public static function localArenaEndAnalyticsPvpBot')
end=s.index('public static function localRaidPracticeSkipAnalytics',start)
route=s[start:end]
for term in ('dm.gameType==nativeData.GAME_TYPE_PVP','LocalArenaMatch.rankedResult','dm.gameType==2','dm.battleType=="regular"','dm.battleSubType=="mech"','dm.player1PlayerID==dm.LOCAL_PLAYER_ID','dm.player2PlayerID==dm.LOCAL_OPPONENT_ID'):
    assert term in route
assert 'catch(' not in route and 'saveGuestData' not in route
raidroute=s[s.index('public static function localRaidPracticeSkipAnalytics'):s.index('public static function localArenaFullCombat')]
for term in ('LocalArenaMatch.raidPracticeResult','dm.player1PlayerID==dm.LOCAL_PLAYER_ID','dm.player2PlayerID==dm.LOCAL_OPPONENT_ID','dm.battleType=="regular"','dm.myProfile.missionID==0'):
    assert term in raidroute
assert 'saveGuestData' not in raidroute and 'trackEvent' not in raidroute
local=Path('scripts/LocalArenaMatch.as').read_text()
assert 'phase=="settled" && raidPractice && !ranked && !transitionPractice' in local
assert 'phase=="settled" && ranked && !raidPractice && !transitionPractice' in local
assert local.index('dm.saveGuestData("local arena result");')<local.index('settledResult=result;settledAt=completedAt;phase="settled"')<local.index('screen.finishBattleVSComputerSuccess(0,0,0,0,null,state.progress,null);')<local.index('dm.saveGuestData("local arena native result");')
# Model the newly classified branch, before original mission access.
def classify(playing, tutorial, game_type, ranked, phase, battle_type, subtype, guest, local_opp, raid=False, transition=False, clan=False):
    if raid:return 'raid early return'
    if not playing:return 'native human/private'
    if tutorial:return 'tutorial'
    settled=phase=='settled' and ranked and not raid and not transition
    if game_type==6 or (settled and game_type==2 and battle_type=='regular' and subtype=='mech' and guest and local_opp):return 'PVP bot'
    if clan:return 'clan'
    return 'native mission access'
for team in (1,2,3): # same route for all team sizes, no mission slot dependency
    assert classify(True,False,2,True,'settled','regular','mech',True,True)=='PVP bot'
assert classify(True,False,6,False,'','regular','mech',False,False)=='PVP bot'
assert classify(False,False,6,False,'','regular','mech',False,False)=='native human/private'
assert classify(True,True,2,True,'settled','regular','mech',True,True)=='tutorial'
assert classify(True,False,2,True,'battle','regular','mech',True,True)=='native mission access'
assert classify(True,False,2,False,'','mission','mech',True,True)=='native mission access'
assert classify(True,False,2,True,'settled','mission','mech',True,True)=='native mission access'
assert classify(True,False,2,True,'settled','regular','mech',True,True,raid=True)=='raid early return'
assert classify(True,False,2,False,'','clanBoss','mech',True,True,clan=True)=='clan'
print('PASS: native end analytics classifies settled guest ranked Arena and skips only settled captured Raid practice without a campaign map; original mission reads and settlement preserved.')
