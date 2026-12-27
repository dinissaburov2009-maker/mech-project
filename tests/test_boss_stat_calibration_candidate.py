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

    def static_methods(abc,names):
        # The shared game.parse() exposes instance traits only. Static methods
        # are encoded in the subsequent class_info records, not instance_info.
        r=game.Reader(abc,4)
        for _ in range(2):
            r.many(max(r.u()-1,0))
        n=max(r.u()-1,0)
        r.p+=8*n
        for _ in range(max(r.u()-1,0)):
            n=r.u();r.p+=n
        for _ in range(max(r.u()-1,0)):
            r.byte();r.u()
        for _ in range(max(r.u()-1,0)):
            r.many(r.u())
        for _ in range(max(r.u()-1,0)):
            kind=r.byte()
            if kind in (7,13,9,14):r.many(2)
            elif kind in (15,16,27,28):r.u()
            elif kind==29:r.u();r.many(r.u())
            else:raise AssertionError(kind)
        for _ in range(r.u()):
            n=r.u();r.u();r.many(n);r.u();flags=r.byte()
            if flags&8:
                for _ in range(r.u()):r.u();r.byte()
            if flags&128:r.many(n)
        for _ in range(r.u()):
            r.u();r.many(2*r.u())
        owners=[]
        for _ in range(r.u()):
            name=r.u();owners.append(names[name][2]);r.u()
            if r.byte()&8:r.u()
            r.many(r.u());r.u();r.traits()
        result={}
        for owner in owners:
            r.u()
            methods={names[n][2]:(n,m) for n,m in r.traits()}
            result[owner]=methods
        return result

    compiled=False
    for tag,_,data in game.read_swf(sys.argv[1])[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]
        names,classes,bodies=game.parse(abc)
        if 'OfflineBosses' not in classes:continue
        methods=static_methods(abc,names)['OfflineBosses']
        for name in ('boss','calibratedPower','fixedSolo','fixedTeam'):
            assert name in methods and methods[name][1] in bodies
        # Release compiler removes trace(); check the actual scope keys and
        # invocation in the static boss method instead.
        import re
        strings=game.string_ids(abc)
        assert {k for k in strings if re.fullmatch(r'[013]:[0-9]+:[012]:[A-Z ]+',k)}==set(cases)|set(boss.solo_fixed_stat_table())|set(boss.team_fixed_stat_table())
        r=game.Reader(abc,bodies[methods['boss'][1]][0])
        n=r.many(5)[-1];code=abc[r.p:r.p+n]
        ci=methods['calibratedPower'][0]
        assert any(bytes([op])+game.enc(ci)+b'\x05' in code for op in (0x46,0x4c))
        for fn in ('fixedSolo','fixedTeam'):
            fi=methods[fn][0]
            assert any(bytes([op])+game.enc(fi)+b'\x06' in code for op in (0x46,0x4c,0x4f))

        compiled=True
    assert compiled, 'Candidate OfflineBosses class not in compiled SWF'
    print('PASS: compiled candidate static methods present; no claim of Android battle execution')
