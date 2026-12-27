"""Check historical video preview against current captured economy, not token parity."""
import csv
from pathlib import Path
root = Path(__file__).resolve().parents[1]
def rows(name):
    with (root / 'data' / name).open() as f:
        return list(csv.DictReader(f))
observed = rows('original_lost_valley_hard_video.csv')
captured = {(int(r['mission'])):r for r in rows('campaign_core_balance_review.csv')
            if r['story']=='0' and r['chapter']=='5' and r['path']=='main' and r['mode']=='Hard'}
assert len(observed)==len(captured)==8
for i,r in enumerate(observed,1):
    assert (r['story'],r['chapter'],r['path'],r['mode'],r['mission'])==('0','5','main','1',str(i))
    assert r['source']=='DRZf3_oQ38g'
    assert int(r['preview_seconds'])<int(r['map_seconds'])<int(r['map_end_seconds'])
    c=captured[i]
    assert r['gold_preview']==c['gold_min']==c['gold_max']
    assert r['xp_preview']==c['xp'] and r['fuel_preview']==c['fuel']
    assert r['box_min']=='0' and r['box_max']==c['original_box_available']=='1'
    assert r['token_preview']=='5' and c['first_clear_tokens']==('10' if i==8 else '2')
    assert (r['outcome']=='victory')==(i<8)
    if i<8:
        assert int(r['gold_collected'])>0 and int(r['xp_collected'])>0
    else:
        assert not r['gold_collected'] and not r['xp_collected']
print('PASS: all 8 Lost Valley historical Hard preview economy tuples match captures; token and boss differences retained')
