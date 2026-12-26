"""Captured core economy and explicit local campaign loot design.

No network calls. Reuses native world-map ordering and the two captured original
metadata sets. Unknown chance estimates are not described as official server data.
"""
from pathlib import Path
import collections,csv,json,re,zipfile,random
THEMES={'MAP_THEME_DESERT':1,'MAP_THEME_FOREST':2,'MAP_THEME_SEA':3,'MAP_THEME_SNOW':4,'MAP_THEME_LAVA':5,'MAP_THEME_WASTELAND':6,'MAP_THEME_TOWER':7}
BASE=Path(__file__).resolve().parents[1]

def mix_rate(story,chapter,mode,mission,main):
    if story==0 and chapter==7 and main and mission==5:return 234/557
    return min(.50,.26+.025*(chapter-1)+.02*mode+(.04 if story==3 else .02 if story==1 else 0))

def fortune_rate(story,chapter,mode):
    if story==0 and chapter==7 and mode==2:return .10
    if story==1 and chapter==7 and mode==1:return .09
    if story==0 and chapter==1 and mode==0:return .09
    return min(.13,.06+.005*(chapter-1)+.01*mode+(.02 if story==3 else .01 if story==1 else 0))

def rows():
    with zipfile.ZipFile(BASE/'reports/capture.zip')as z: original=json.loads(z.read('original_capture_clean.json').decode('utf-8-sig'))['initial']['general']['campaignMissionsData']
    second=json.loads((BASE/'original_server_data.json').read_text(encoding='utf-8-sig'))['campaignMissionsData']
    source=(BASE/'extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
    calls=re.findall(r'this\.(createWorldMap\w+LocationData)\((.*?)\);',source)
    assert len(calls)==83
    out=[]
    for story in (0,1,3):
        n=collections.Counter()
        for loc,(kind,args) in enumerate(calls):
            if kind!='createWorldMapMissionLocationData':continue
            p=args.split(','); chapter=1 if len(p)<5 else THEMES[p[5]]; main=not(len(p)>3 and p[3]=='false'); n[chapter,main]+=1; mission=n[chapter,main];boss='SUB_TYPE_MISSION_BOSS' in args
            for mode,r in enumerate(original[str(story)][str(loc)]):
                alt=second[str(story)][str(loc)][mode];assert r==alt,(story,chapter,mission,mode)
                eligible=bool(r['max']['boxes']);fuel=r['battleCreditsCost'];g0,g1=r['min']['gold'],r['max']['gold'];xp=r['min']['xp'];g=(g0+g1)/2
                total=mix_rate(story,chapter,mode,mission,main) if eligible else 0
                fortune=fortune_rate(story,chapter,mode) if eligible and boss else 0
                first=bool(eligible and boss)
                out.append(dict(story=story,team_size={0:1,1:2,3:3}[story],chapter=chapter,path='main' if main else 'side',mission=mission,location=loc,mode=['Normal','Hard','Insane'][mode],boss=int(boss),fuel=fuel,gold_min=g0,gold_max=g1,xp=xp,first_clear_tokens=r['firstClearRewardTokens'],enemy_rating=r['enemyPowerRating'],difficulty_multiplier=r['difficultyMultiplier'],original_box_available=int(eligible),local_repeat_mix=round(total-fortune,6),local_repeat_fortune=round(fortune,6),local_repeat_any_box=round(total,6),local_first_boss_fortune=int(first),local_first_boss_epic_power_unit=int(first),expected_repeat_cards=round((total-fortune)*2.5+fortune*2,4),gold_per_fuel=round(g/fuel,2),xp_per_fuel=round(xp/fuel,2),evidence='two original captures: economy/eligibility; local approx: hidden drop weights'))
    assert len(out)==684
    return out

def validate(data):
    for r in data:
        assert 0<=r['local_repeat_fortune']<=r['local_repeat_any_box']<=.5
        assert abs(r['local_repeat_mix']+r['local_repeat_fortune']-r['local_repeat_any_box'])<=.000002
        if not r['original_box_available']:assert not r['local_repeat_any_box'] and not r['local_first_boss_fortune']
        if r['local_first_boss_fortune']:assert r['boss'] and r['local_first_boss_epic_power_unit']
    fixed=[r for r in data if r['story']==0 and r['chapter']==7 and r['path']=='main' and r['mission']==5]
    assert len(fixed)==3 and all(abs(r['local_repeat_any_box']-234/557)<1e-6 for r in fixed)
    # Seeded Monte Carlo exercises the same mutually-exclusive selection
    # rule on early, measured mid-late, final boss, and ineligible rows.
    rng=random.Random(67)
    for r in [next(x for x in data if x['local_repeat_any_box']==0),next(x for x in data if 0<x['local_repeat_any_box']<.3),fixed[0],next(x for x in data if x['story']==0 and x['chapter']==7 and x['boss'] and x['mode']=='Insane')]:
        n=50000;mix=fortune=0
        for _ in range(n):
            q=rng.random()
            if q<r['local_repeat_fortune']:fortune+=1
            elif q<r['local_repeat_any_box']:mix+=1
        assert abs(mix/n-r['local_repeat_mix'])<.01 and abs(fortune/n-r['local_repeat_fortune'])<.01
    return True
if __name__=='__main__':
    data=rows();validate(data);out=BASE/'data/campaign_core_balance_review.csv'
    with out.open('w',newline='',encoding='utf-8')as f:
        w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
    print('684 core rows, exact captured economy and box availability, approx loot progression; seeded simulation passed.')
    for s in (0,1,3):
        a=[r for r in data if r['story']==s]
        print(f'{s}: eligible {sum(r["original_box_available"] for r in a)}/228; first boss Fortune {sum(r["local_first_boss_fortune"] for r in a)}; main Normal first clear gold range {min(r["gold_min"] for r in a if r["mode"]=="Normal")}–{max(r["gold_max"] for r in a if r["mode"]=="Normal")}')
