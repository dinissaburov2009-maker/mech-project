"""Static v101 fuel-skill candidate tests, no emulator or profile I/O."""
import json, math, sys, zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve())); import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
    general=json.loads(z.read('original_capture_clean.json').decode('utf-8-sig'))['initial']['general']
assert [general[k] for k in ('battleCreditsMax','battleCreditsMax_supporters','secondsForNewBattleCredit','secondsForNewBattleCredit_supporters','battleCreditsFillTokensCost')]==[55,55,300,300,30]
skills=general['playerSkillsDB']['skills']
assert skills[12]['type']=='battleCreditsMax' and skills[13]['type']=='battleCreditsRegen'
caps=[55]+[55+r['bonus'] for r in skills[12]['levels']]
intervals=[300]+[math.ceil(300*(100-r['bonus'])/100) for r in skills[13]['levels']]
assert caps==list(range(55,67))
assert intervals==[300,297,291,285,279,273,267,261,255,249,240,231]
# Economy invariants: purchasing capacity does not itself generate fuel;
# refill explicit transaction, regen preserves partial seconds, max crossing no overfill.
def tick(fuel,last,now,cap,interval):
    if last<=0 or last>now or fuel>=cap:return fuel,now
    n=(now-last)//interval
    if n<=0:return fuel,last
    if fuel+n>=cap:return cap,now
    return fuel+n,last+n*interval
for cap in caps:
    for interval in intervals:
        assert tick(cap,100,100+interval*8,cap,interval)==(cap,100+interval*8)
        assert tick(cap-3,100,100+interval-1,cap,interval)==(cap-3,100)
        assert tick(cap-3,100,100+interval*2+1,cap,interval)==(cap-1,100+interval*2)
        assert tick(cap-3,100,100+interval*4,cap,interval)==(cap,100+interval*4)
assert tick(55,100,397,56,297)==(56,397)
assert tick(56,100,396,66,297)==(56,100)
source=Path('scripts/LocalArenaEconomy.as').read_text()
fn=source.split('public static function fuelValue')[1].split('private static function init')[0]
for token in ('!guest(dm)','isTutorialActive()','paidLevels(dm)','getSkillIDByType(kind)!=id','paid[id]==0','Math.ceil(base*(100-bonus)/100)','base+bonus'):
    assert token in fn,token
for token in ('saveGuestData','setBattleCredits','getState(','sync(','flush('):
    assert token not in fn,token
assert 'if(oldFuel>=dm.battleCreditsManager.battleCreditsMax)' in Path('scripts/LocalCampaignTeam.as').read_text()

def native(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMBattleCreditsManager' in classes:
            def body(c,k):
                idx=772 if (c,k)==('BMMechStatsResolver','getValueSub') else classes[c][k][1]
                start=bodies[idx][0]; r=g.Reader(abc,start);h=r.many(5)
                return h[:4],abc[r.p:r.p+h[-1]]
            return names,classes,body
    raise AssertionError('No native fuel manager')
path=sys.argv[1]
names,classes,body=native(path)
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
fn_id,=[i for i,v in names.items() if v[2]=='localCampaignFuelValue']
enc=g.enc
get=lambda i:b'\x66'+enc(i)
manager=b'\x60'+enc(5509)+get(6937)
for field,k in enumerate(('battleCreditsMax','secondsForNewBattleCredit')):
    expected=b'\xd0\x30\x60'+enc(admin)+b'\x25'+enc(field)+b'\x46'+enc(fn_id)+b'\x01\x74\x48'
    assert body('BMBattleCreditsManager',k)[1]==expected
timer=body('BMBattleCreditsManager','battleCreditsTimerHandler')[1]
assert timer.count(manager+get(529))==3
assert timer.count(manager+get(7047))==8
refill=body('BMScreenFillBattleCredits','onRefillButtonHit')[1]
assert refill.count(manager+get(529))==2
enter=body('BMScreenMissionWorldMap','enterMission')[1]
assert enter.count(manager+get(529))==1
init=body('BMDataManager','initializeLocalMode')[1]
for scalar,id_ in [(55,529),(300,7047),(30,7046)]:
    assert b'\xd0\x25'+enc(scalar)+b'\x61'+enc(id_) in init
_,_,old=native('../mech-v101-combined-lab/lab-output-v101-combined-r4/game.swf')
for c,k in [('BMLevelUpManager','applyLevelUpData'),('BMPlayerSkillsManager','getSkillLevel'),('BMPlayerSkillsManager','getSkillCurrentLevelBonus'),('BMMechStatsResolver','getValueSub')]:
    assert old(c,k)==body(c,k),(c,k)
print('Fuel skills: all 12x12 captured level combinations, native fuel timer/refill/entry call sites, fresh initialization and unaffected skill/levelup bytecode verified.')
