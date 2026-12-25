"""The paid local guest uses original skill arithmetic in Arena/Workshop only."""
import json, math, sys, zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g

def native(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMMechStatsResolver' in classes:
            assert names[17553][2]=='getValueSub'
            def body(i):
                r=g.Reader(abc,bodies[i][0]);h=r.many(5);return h[:4],abc[r.p:r.p+h[-1]]
            return names,body
    raise AssertionError('No native skill resolver')
original,old=native('raw_assets/bmmClientCC.swf')
names,new=native(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
allow,=[i for i,v in names.items() if v[2]=='localArenaSkillAllowedID']
assert allow>admin+39
array=bytes.fromhex('62056695386205669638620566973862056698385604')
extra=b'\x60'+g.enc(admin)+b'\xd3\x46'+g.enc(allow)+b'\x01'
assert old(772)[1].count(array)==1
assert new(772)==([6,11,3,4],old(772)[1].replace(array,array[:-2]+extra+b'\x56\x05'))
# All native public resolver methods and native player profile lookup unchanged.
for idx in list(range(761,772))+[773]:assert old(idx)==new(idx),idx
source=Path('scripts/LocalArenaEconomy.as').read_text()
gate=source.split('public static function allowedPlayerID')[1].split('private static function init')[0]
for required in ('pid!=dm.LOCAL_PLAYER_ID','!guest(dm)','isTutorialActive()', 'LocalArenaMatch.fullCombat(dm)',
                 'LocalArenaMatch.active','(dm.gameType!=1 && dm.gameType!=2)','sm.isScreenOpened(C.SCR_WORKSHOP)',
                 'sm.isBattleOpened()', 'levels.length!=24','s.skills.length!=24','m.skillsData.length!=24',
                 'levels[i]===undefined','s.skills[i]===undefined','!isFinite(v)','v<0','v!=Math.floor(v)',
                 'v>m.skillsData[i].levelsTotal','v!=Number(s.skills[i])','return any?pid:fallback;','catch(e:Error){return fallback;}'):
    assert required in gate,required
assert 'getState(' not in gate and 'sync(' not in gate and 'saveGuestData(' not in gate and '.flush(' not in gate
full=Path('scripts/LocalArenaMatch.as').read_text().split('public static function fullCombat')[1].split('public static function')[0]
for expected in ('phase=="starting"||phase=="battle"','!raidPractice','dm.gameType==2','dm.battleType=="regular"','dm.battleSubType=="mech"','dm.player2PlayerID==dm.LOCAL_OPPONENT_ID'):
    assert expected in full,expected
with zipfile.ZipFile('reports/capture.zip') as z:
    skills=json.loads(z.read('original_capture_clean.json'))['initial']['general']['playerSkillsDB']['skills']
assert len(skills)==24 and skills[0]['type']=='energyBase' and skills[0]['levels'][0]=={'bonus':1,'cost':2}
assert math.ceil(26*(100+skills[0]['levels'][0]['bonus'])/100)==27
print('Native skill resolver: 24 captured tables, exact original arithmetic, local owner Arena/Workshop gate only; tutorial/campaign/raid/opponent/online/replay unchanged.')
