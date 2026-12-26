"""Static still evidence, never claim a server map or infer hidden subtypes."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
from campaign_map_observations import layouts
data=json.loads(Path('data/original_insane_storyboard_observations.json').read_text())
assert len(data['maps'])==21
assert {(x['story'],x['chapter']) for x in data['maps']}=={(s,c) for s in (0,1,3) for c in range(1,8)}
assert all(x['s']>0 and x['state'] for x in data['maps'])
r=data['refined_native_candidate']; assert r['stories']==[1,3] and r['chapter']==2 and r['mission']==7
all_maps=layouts()
for story in r['stories']:
    k=f"{story}:{r['chapter']}:main:{r['mission']}"
    a=all_maps[k]
    assert (a['rows'],a['columns'],a['startLocation'],a['layout'],a['mode'])==(r['rows'],r['columns'],r['startLocation'],r['layout'],2)
assert len(data['reward_corroboration'])==3
print('21 visually inspected Insane boss boards; two mode-scoped symbol-matched reconstructions, not exact server maps.')
