"""Structural checks for visually transcribed original solo Insane boss boards.

Geometry only: generic enemy roles and unknown structure silhouettes, never
passed to the game as an exact native layout.
"""
import csv
from collections import Counter, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def read(name):
    with (ROOT / 'data' / name).open(newline='') as f:
        return list(csv.DictReader(f))

def tiles(layout):
    result = {}
    for group in layout.split('|'):
        code, *cells = group.split('_')
        assert cells
        for cell in map(int, cells):
            assert cell not in result, (code, cell, 'duplicate')
            result[cell] = code
    return result

boards = read('original_1v1_insane_boss_geometry.csv')
assert len(boards) == 6 and {int(r['chapter']) for r in boards} == set(range(2, 8))
index = {(r['chapter'], r['mission']): r for r in read('original_1v1_insane_boss_board_index.csv')}
roles = {'BS','ME','TK','JP'}
shapes = {'BUNKER','ROUND','CYLINDER','SQUARE','TRIANGLE','RAMP','TOWER3','WINGS'}
known_codes = roles | shapes | {'X1','XX','L1','L2','L3','CA2','CA3','CB1'}
expected = {
    2: {'BS':1,'ME':2,'TK':2},
    3: {'BS':1,'ME':2,'TK':2,'JP':1},
    4: {'BS':1,'ME':2,'TK':2,'JP':1},
    5: {'BS':1,'ME':2,'TK':4},
    6: {'BS':1,'ME':2,'TK':2,'JP':4},
    7: {'BS':1,'ME':4,'TK':2},
}
for r in boards:
    assert r['story']=='0' and r['path']=='main' and r['mode']=='2'
    chapter = int(r['chapter'])
    rows,cols,start = (int(r[k]) for k in ('rows','columns','start'))
    source = index[(r['chapter'], r['mission'])]
    assert r['source']==source['source'] and r['source_seconds']==source['source_seconds']
    assert source['frame_state']=='pre_action_entry'
    assert (rows, cols)==(int(source['rows_including_gate']),int(source['columns']))
    assert int(r['gate_seconds'])==int(r['source_seconds'])+1
    assert start==(rows-1)*cols+(cols+1)//2
    celltypes=tiles(r['geometry'])
    assert set(celltypes.values())<=known_codes
    assert start not in celltypes and all(0<k<=rows*cols for k in celltypes)
    assert Counter(code for code in celltypes.values() if code in roles)==expected[chapter]
    assert {k for k,v in celltypes.items() if v=='XX'}==set(range((rows-1)*cols+1,rows*cols+1))-{start}
    blocked={k for k,v in celltypes.items() if v in ('X1','XX')}
    seen={start}; queue=deque([start])
    while queue:
        p=queue.popleft()
        x,y=(p-1)%cols,(p-1)//cols
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            a,b=x+dx,y+dy
            if 0<=a<cols and 0<=b<rows:
                q=b*cols+a+1
                if q not in seen and q not in blocked:
                    seen.add(q);queue.append(q)
    assert {k for k,v in celltypes.items() if v in roles}<=seen
    assert {k for k,v in celltypes.items() if v.startswith('L')}<=seen

# Earlier partial native candidate for OD8 and newly observed full board agree
# on every cell. Shape/role compatibility, NOT a new element assertion.
od=next(r for r in boards if r['chapter']=='7')
prior=next(r for r in read('campaign_map_observations.csv') if (r['story'],r['chapter'],r['path'],r['mission'])==('0','7','main','8'))
assert prior['mode']=='2' and (prior['rows'],prior['columns'],prior['start'])==(od['rows'],od['columns'],od['start'])
convert={'B1':'BS','M2':'ME','T2':'TK','SI1':'BUNKER','SB1':'WINGS'}
prior_generic={k:convert.get(v,v) for k,v in tiles(prior['layout']).items()}
assert prior_generic==tiles(od['geometry'])
print('PASS: 6 complete 1v1 Insane boss board geometries; OD8 all occupied cells corroborated. Evidence only.')
