"""Validate observed original map coin denominations and capture preview linkage."""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(n):
    with (ROOT/'data'/n).open(newline='') as f:return list(csv.DictReader(f))
rows=read('original_1v1_insane_gold_pickups.csv')
captured=read('campaign_core_balance_review.csv')
assert len(rows)==7 and [int(r['chapter']) for r in rows]==list(range(1,8))
assert len({r['single_gold'] for r in rows})==7
for r in rows:
    unit=int(r['single_gold'])
    assert int(r['double_gold'])==unit*2
    if r['triple_gold']:assert int(r['triple_gold'])==unit*3
    c=next(x for x in captured if all(x[k]==r[k] for k in ('story','chapter','path','mission')) and x['mode']=='Insane')
    assert (int(c['gold_min']),int(c['xp']))==(int(r['captured_preview_gold']),int(r['captured_preview_xp']))
    assert int(r['pre_pickup_gold'])<int(r['final_win_loot_gold'])
    assert int(r['pre_pickup_xp'])<int(r['final_win_loot_xp'])
assert [int(r['final_win_loot_gold'])-int(r['captured_preview_gold']) for r in rows]==[-2,40,30,240,0,265,156]
assert [int(r['final_win_loot_xp'])-int(r['captured_preview_xp']) for r in rows]==[-2,-2,0,-1,0,0,-6]
print('PASS: 7 distinct gold pile denominations; captured previews and observed final map ledgers linked. Not a structure reward formula.')
