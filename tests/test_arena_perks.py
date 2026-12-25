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
            return names,body,classes
    raise AssertionError('No native skill resolver')
original,old,old_classes=native('raw_assets/bmmClientCC.swf')
names,new,new_classes=native(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
allow,=[i for i,v in names.items() if v[2]=='localArenaSkillAllowedID']
assert allow>admin+39
array=bytes.fromhex('62056695386205669638620566973862056698385604')
extra=b'\x60'+g.enc(admin)+b'\xd3\x46'+g.enc(allow)+b'\x01'
assert old(772)[1].count(array)==1
assert new(772)==([6,11,3,4],old(772)[1].replace(array,array[:-2]+extra+b'\x56\x05'))
# All native public resolver methods and native player profile lookup unchanged.
for idx in list(range(761,772))+[773]:assert old(idx)==new(idx),idx
# Initial Workshop.Initialize runs before native screen-open bookkeeping.
# Only its native showCurrentMechData panel call is wrapped; original native
# BMScreensManager, panel and skill arithmetic remain byte-for-byte identical.
summary,=[i for i,v in names.items() if v[2]=='localArenaWorkshopSummary']
assert summary>allow
caller=old_classes['BMScreenWorkshop']['showCurrentMechData'][1]
call=bytes.fromhex('d066896bd066e7784f8a2201')
scoped=b'\x60'+g.enc(admin)+bytes.fromhex('d066896bd066e778')+b'\x4f'+g.enc(summary)+b'\x02'
assert old(caller)[1].count(call)==1
assert new(caller)==([6,1,13,14],old(caller)[1].replace(call,scoped))
for owner,method in [('BMScreensManager','addScreen'),('BMScreenWorkshop','initialize'),('BMItemInfoPanel','showMech'),('BMItemPropertiesPanel','showMech')]:
    idx=old_classes[owner][method][1];assert new(idx)==old(idx),(owner,method)
panel=old(old_classes['BMItemPropertiesPanel']['showMech'][1])[1]
assert b'\x46'+g.enc(17546)+b'\x02' in panel
source=Path('scripts/LocalArenaEconomy.as').read_text()
gate=source.split('public static function allowedPlayerID')[1].split('private static function init')[0]
for required in ('pid!=dm.LOCAL_PLAYER_ID','!guest(dm)','isTutorialActive()', 'LocalArenaMatch.fullCombat(dm)',
                 'workshopPreviewDepth==0','LocalArenaMatch.active','(dm.gameType!=1&&dm.gameType!=2)',
                 'paidLevels(dm)','levels.length!=24','levels[i]===undefined','Number(levels[i])!=paid[i]',
                 'return pid;','catch(e:Error){return fallback;}'):
    assert required in gate,required
paid=source.split('private static function paidLevels')[1].split('public static function allowedPlayerID')[0]
for required in ('s.skills.length!=24','m.skillsData.length!=24','s.skills[i]===undefined','!isFinite(v)',
                 'v<0','v!=Math.floor(v)','v>m.skillsData[i].levelsTotal','return any?levels:null;'):
    assert required in paid,required
preview=source.split('public static function showWorkshopMech')[1].split('private static function paidLevels')[0]
for required in ('guest(dm)','!LocalArenaMatch.active','(dm.gameType==1||dm.gameType==2)',
                 'sm.screenWorkshop!=null&&sm.screenBattle==null','isTutorialActive()',
                 'authorized=true;', 'if(authorized)workshopPreviewDepth++;',
                 'try {panel.showMech(structure);}', 'finally {if(authorized)workshopPreviewDepth--;}'):
    assert required in preview,required
for section in (gate,paid,preview):
    assert 'getState(' not in section and 'sync(' not in section and 'saveGuestData(' not in section and '.flush(' not in section and 'dm.myProfile.skills=' not in section
full=Path('scripts/LocalArenaMatch.as').read_text().split('public static function fullCombat')[1].split('public static function')[0]
for expected in ('phase=="starting"||phase=="battle"','!raidPractice','dm.gameType==2','dm.battleType=="regular"','dm.battleSubType=="mech"','dm.player2PlayerID==dm.LOCAL_OPPONENT_ID'):
    assert expected in full,expected
with zipfile.ZipFile('reports/capture.zip') as z:
    skills=json.loads(z.read('original_capture_clean.json'))['initial']['general']['playerSkillsDB']['skills']
assert len(skills)==24 and skills[0]['type']=='energyBase' and skills[0]['levels'][0]=={'bonus':1,'cost':2}
assert math.ceil(26*(100+skills[0]['levels'][0]['bonus'])/100)==27
print('Native skill resolver: 24 captured tables, exact original arithmetic, local owner Arena and exact synchronous Workshop summary scope; tutorial/campaign/raid/opponent/online/replay unchanged.')
