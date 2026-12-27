"""Independent BIGBOY and historical OD5 reward cross-check, no runtime changes."""
import csv,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(n):
    with (ROOT/'data'/n).open(newline='') as f:return list(csv.DictReader(f))
hud=read('original_2022_jiyoon_f2p_hud.csv')
assert len(hud)==6
boss=[r for r in hud if r['display_name']=='BIGBOY']
assert len(boss)==3
scale={'Normal':.6,'Hard':1.5,'Insane':2}
for r in boss:
    assert tuple(int(r['max_'+k]) for k in ('hp','energy','heat'))==tuple(math.floor(x*scale[r['difficulty']]+.5) for x in (1138,208,250))
ledger=read('original_2022_jiyoon_od5_ledger.csv')
for r in ledger:
    for k in ('gold','xp'):
        assert int(r['count'])*int(r[k+'_per'])==int(r[k+'_total'])
assert sum(int(r['gold_total']) for r in ledger)==10125
assert sum(int(r['xp_total']) for r in ledger)==19000
assert int(ledger[0]['gold_total'])==525 and int(ledger[0]['xp_total'])==0
assert sum(int(r['gold_total']) for r in ledger[1:])==9600
print('PASS: independent BIGBOY three-mode reference; historical OD5 ledger reconciles to 10,125G/19,000XP.')
