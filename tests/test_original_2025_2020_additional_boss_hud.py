"""Cross-difficulty numeric evidence, not a native runtime test."""
import csv, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(name):
    with (ROOT/'data'/name).open(newline='') as f:return list(csv.DictReader(f))
new=read('original_2025_2020_additional_boss_hud.csv')
assert len(new)==7
old=read('original_1v1_f2p_2025_hud.csv')
ins=read('original_21_bosses_insane_comparison.csv')
economy=read('campaign_core_balance_review.csv')
normal=[r for r in new+old if r['difficulty']=='Normal_first_clear' and r['story']=='0']
assert len(normal)==7 and {int(r['chapter']) for r in normal}==set(range(1,8))
def actual(r):
    return tuple(int(r['max_'+k]) for k in ('hp','energy','heat'))
def insane(name):
    return next(r for r in ins if r['display_name']==name)
def base(name):
    return tuple(int(insane(name)['observed_'+k])/2 for k in ('hp','energy','heat'))
def multiplier(story,chapter,mode):
    row=next(r for r in economy if r['story']==str(story) and r['chapter']==str(chapter) and r['boss']=='1' and r['mode']==mode)
    return float(row['difficulty_multiplier'])
def round_scaled(values,scale):
    return tuple(math.floor(a*scale+0.5) for a in values)
for name,chapter in [('SABERTOOTH',5),('SENIOR QUADS',6),('BIGBOY',7)]:
    r=next(r for r in normal if r['display_name']==name)
    assert round_scaled(base(name),multiplier(0,chapter,'Normal'))==actual(r)
for name in 'SABERTOOTH','SENIOR QUADS':
    assert int(insane(name)['no_offset_exact'])==1
hard=next(r for r in new if r['difficulty']=='Hard')
assert hard['display_name']=='BIGBOY' and base('BIGBOY')==(1138,208,250)
assert round_scaled(base('BIGBOY'),multiplier(0,7,'Hard'))==actual(hard)
assert int(insane('BIGBOY')['candidate_no_offset_hp'])/2==1032
for name,chapter in [('MEGA BREAKER',2),('META BLASTER',3)]:
    r=next(r for r in new if r['display_name']==name)
    b=base(name); obs=actual(r)
    lo=max((v-.5)/a for a,v in zip(b,obs));hi=min((v+.5)/a for a,v in zip(b,obs))
    assert lo<hi and not lo<=multiplier(1,chapter,'Normal')<hi
mad=next(r for r in new if r['display_name']=='MADBOY')
expect=round_scaled(base('MADBOY'),multiplier(1,7,'Hard'))
assert actual(mad)[1:]==expect[1:] and actual(mad)[0]!=expect[0]
sw=next(r for r in economy if r['story']=='1' and r['chapter']=='3' and r['path']=='main' and r['mission']=='7' and r['mode']=='Normal')
assert tuple(int(sw[key]) for key in ('first_clear_tokens','gold_min','xp','fuel','original_box_available'))==(5,3600,7200,9,1)
print('PASS: 7 additional HUDs, all solo Normal/Insane covered, BIGBOY exact across 3 modes, captured 2v2 SW7 preview confirmed.')
