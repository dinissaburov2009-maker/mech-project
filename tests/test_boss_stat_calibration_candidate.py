"""Evidence-scoped boss stat-item PR candidate; does not claim native HUD parity."""
import csv, json, math, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import offline_bosses as boss

def read(name):
    with (ROOT/'data'/name).open(newline='') as f:
        return list(csv.DictReader(f))

obs=read('original_21_bosses_insane_comparison.csv')
new=read('original_2025_2020_additional_boss_hud.csv')
econ=read('campaign_core_balance_review.csv')
cases={}
for r in obs:
    if r['no_offset_exact']=='1':
        key=':'.join((r['story'],r['slot'],'2',r['display_name']))
        cases[key]=[int(r['captured_pr']),float(r['captured_multiplier'])]
assert len(cases)==13
# Normal scope is deliberately limited to the two 2025 first-clear observations
# whose trio of maxima also matches the captured zero-offset Insane model.
for name in ('SABERTOOTH','SENIOR QUADS'):
    ir=next(r for r in obs if r['display_name']==name)
    nr=next(r for r in new if r['display_name']==name and r['difficulty']=='Normal_first_clear')
    er=next(r for r in econ if r['story']=='0' and r['location']==ir['slot'] and r['mode']=='Normal')
    scale=float(er['difficulty_multiplier'])
    assert scale=={'SABERTOOTH':0.52,'SENIOR QUADS':0.62}[name]
    assert int(er['enemy_rating'])==int(ir['captured_pr'])
    assert ir['no_offset_exact']=='1'
    for k in ('hp','energy','heat'):
        assert math.floor(int(ir['observed_'+k])*scale/2+.5)==int(nr['max_'+k])
    cases[':'.join(('0',ir['slot'],'0',name))]=[int(ir['captured_pr']),scale]
assert len(cases)==15 and boss.verified_power_table()==cases

# Every one of 21 bosses × all 3 modes resolves to a whitelisted rule only at
# its exact location/mode, including all Hard and eight unmatched Insane rows.
for r in obs:
    for mode in range(3):
        key=':'.join((r['story'],r['slot'],str(mode),r['display_name']))
        matched=key in cases
        assert matched==(mode==2 and r['no_offset_exact']=='1' or mode==0 and r['display_name'] in ('SABERTOOTH','SENIOR QUADS'))
        for wrongkey in (key+':extra','2:'+key.split(':',1)[1]):
            assert wrongkey not in cases
assert all(not k.endswith(':BIGBOY') for k in cases)

src=boss.generate()
assert ('private static const VERIFIED_POWER:Object='+json.dumps(cases,separators=(',',':'))+';') in src
# Verify candidate generator's narrow native dispatch and fallback scope.
assert 'var fallback:int=base+2;' in src
assert 'base!=rule[0]' in src and 'campaignValue(7,story,location,mode)!=rule[1]' in src
assert 'dm.player1PlayerID!=dm.LOCAL_PLAYER_ID' in src and 'dm.guestSharedObject==null' in src
assert 'dm.myProfile==null || dm.raidData==null || dm.raidData.isRaidInProgress()' in src
assert 'loc.campaignID!=location || loc.bossID!=name' in src
assert 'mode==0 && dm.singlePlayerM.didCompleteSlot(story,location,mode)' in src
assert 'var power:int=MechAdmin.campaignValue(6,story,location,mode)+2;' in src
assert 'var statPower:int=calibratedPower(dm,story,location,String(row.name),mode);' in src
assert 'field=="torso" || field=="leg" || field.indexOf("module")==0' in src
assert 'getItemFromChainByPowerRating(id,statSlot?statPower:power)' in src
assert 'field=="perk" ? id' in src
print('PASS: 15 evidence-scoped stat-item cases; all other boss modes retain prior +2')

if len(sys.argv)>1:
    sys.path.insert(0,str(ROOT/'tools'))
    import local_campaign as game
    compiled=False
    for tag,_,data in game.read_swf(sys.argv[1])[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]
        names,classes,bodies=game.parse(abc)
        if 'OfflineBosses' not in classes:continue
        assert 'boss' in classes['OfflineBosses']
        assert 'calibratedPower' in classes['OfflineBosses']
        assert 'Local boss calibration fallback' in game.string_ids(abc)
        compiled=True
    assert compiled, 'Candidate OfflineBosses class not in compiled SWF'
    print('PASS: compiled candidate class present; no claim of Android battle execution')
