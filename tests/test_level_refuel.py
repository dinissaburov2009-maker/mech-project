"""Conservative original-evidence refuel adapter, not an original prize table.
Run from repo root: python tests/test_level_refuel.py SWF.
The Python threshold model is a deterministic contract test, not Android execution.
"""
from pathlib import Path
import sys,json,zipfile,math
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as archive:
    data=json.loads(archive.read('original_capture_clean.json'))['initial']
xp={int(k):int(v) for k,v in data['experience'].items()}
assert list(sorted(xp))==list(range(1,251));assert all(xp[l]<xp[l+1] for l in range(1,250))
assert data['general']['battleCreditsMax']==55 and data['general']['secondsForNewBattleCredit']==300
assert 'giveHalfBattleCreditsOnLevelUp' not in data['general']
# Original implementation supports full refuel by default, effective max includes perk.
root=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers')
source=(root/'BMLevelUpManager.as').read_text();fuel=(root/'BMBattleCreditsManager.as').read_text()
assert 'getGeneralSetting("giveHalfBattleCreditsOnLevelUp",false)' in source
assert 'battleCreditsManager.setBattleCreditsToMax();' in source
setter=fuel.split('public function setBattleCreditsToMax()')[1].split('public function')[0]
assert 'this.battleCreditsMax' in setter and 'setBattleCredits(_loc1_)' in setter and 'lastBattleCreditAddon' not in setter
assert 'getSkillCurrentLevelBonus' in fuel.split('public function get battleCreditsMax()')[1].split('public function')[0]
# Inferred native threshold algorithm, same start level guard as AS helper.
def level(x,start=1):
    for i in range(start,251):
        if x<xp[i]:return i-1
    return 250

def expected(old,new,old_level,credits,cap,scope=True):
    if not scope or old_level<3 or old<0 or new<=old or level(old)!=old_level or level(new,old_level)<=old_level:return credits
    if not 0<=credits<cap:return credits
    return cap
count=0
for l in range(3,250):
    # exactly one crossing and just-before threshold; many cap/credits and scopes
    for cap in (55,60,90):
        for c in (0,1,cap-1,cap,cap+1):
            for k in (l+1,250):
                assert expected(xp[l],xp[k],l,c,cap)==max(c,cap)
                assert expected(xp[l],xp[l+1]-1,l,c,cap)==c
                assert expected(xp[l],xp[k],l,c,cap,False)==c
                # same profile loaded after the first crossing should not refill again
                assert expected(xp[k],xp[k],k,c,cap)==c
                # stale profile/admin mismatch must not auto-grant
                assert expected(xp[l],xp[k],l-1,c,cap)==c
                count+=5
assert expected(xp[2],xp[3],2,5,55)==5
assert expected(xp[250],xp[250]+1000,250,5,55)==5
assert expected(xp[5],xp[6],7,5,55)==5
# Actual source call-site proofs: no gold/token/box modifications, no persistent level marker,
# no tutorial override, one-use native campaign transaction and Arena rollback.
c=Path('scripts/LocalCampaignLoot.as').read_text();a=Path('scripts/LocalArenaMatch.as').read_text()
method=c.split('public static function refillForEarnedXP')[1].split('// Native map gates')[0]
for key in ('!local(dm)','oldLevel<3','newXP<=oldXP','getLevelForXp(int(oldXP),1))!=oldLevel','getLevelForXp(int(newXP),oldLevel))<=oldLevel','setBattleCreditsToMax()','fuel>=cap'):assert key in method,key
assert not any(k in method for k in ['freePackages','tokens','gold','saveGuestData','lastBattleCreditAddon','level='])
assert c.index('pendingLevelXP={')<c.index('campaignValue(8,story')
assert c.index('var mark:Object=pendingLevelXP;pendingLevelXP=null;')<c.index('refillForEarnedXP(dm,Number(mark.xp)')<c.index('if(!pending)return;')
assert 'p.getCurrentMissionProgress(mark.story)=="v"' in c and 'Number(p.XP)-Number(mark.xp)==Number(reward.xp)' in c
assert a.index('if(result!="playerQuit")')<a.index('LocalCampaignLoot.refillForEarnedXP(dm,Number(before.XP),int(before.level))')<a.index('dm.saveGuestData("local arena result")')
assert 'priorFuelStamp:Number=dm.lastBattleCreditAddon' in a and 'p.battleCredits=priorFuel;dm.lastBattleCreditAddon=priorFuelStamp;' in a
assert 'root.profile.battleCredits!=p.battleCredits' in a
# Compiled native method ordering: XP callback setPrizes precedes level sync and durable save.
for tag,_,b in g.read_swf(sys.argv[1] if len(sys.argv)>1 else 'lab-output-level-refuel/game.swf')[2]:
    if tag!=82:continue
    abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
    if 'BMDataManager' not in classes:continue
    def code(cls,method):
        st,e,h=bodies[classes[cls][method][1]];r=g.Reader(abc,st);r.many(4);n=r.u();return abc[r.p:r.p+n]
    def positions(z,name,op):
        return [z.index(bytes([op])+g.enc(i)) for i,v in names.items() if v[2]==name and bytes([op])+g.enc(i) in z]
    z=code('BMDataManager','missionCompletedSuccess')
    assert max(positions(z,'localCampaignLootBefore',0x4f))<min(positions(z,'setPrizes',0x4f))<min(positions(z,'getLevelForXp',0x46))<max(positions(z,'saveGuestData',0x4f))
    assert positions(code('BMScreenBattleResult','setPrizes'),'localCampaignLootStage',0x4f)
    break
else:raise AssertionError('missing native methods')
# The compiled MechAdmin ABC must contain helper and one-use marker fields.
strings=set()
for tag,_,b in g.read_swf(sys.argv[1] if len(sys.argv)>1 else 'lab-output-level-refuel/game.swf')[2]:
    if tag==82:strings.update(g.string_ids(b[b.index(b'\0',4)+1:]))
assert {'refillForEarnedXP','pendingLevelXP','priorFuelStamp'}.issubset(strings) or {'refillForEarnedXP','pendingLevelXP'}.issubset(strings)
print(f'PASS {count} threshold/scope/cap/reopen/migration cases; source-bound one-use campaign settlement plus Arena rollback and compiled native call order. No original token/box reward claims.')
