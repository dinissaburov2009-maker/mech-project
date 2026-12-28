import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'data/raid_video_observations.json'
if not P.exists(): P=ROOT.parent/'durable/data/raid_video_observations.json'
old=json.loads(P.read_text())
new=json.loads((ROOT/'data/raid_round7_2021_public_observations.json').read_text())
class TestR7(unittest.TestCase):
 def test_six_tiers(self):
  self.assertEqual([r['tier'] for r in new['records']],list(range(1,7)))
  self.assertEqual([r['team'] for r in new['records']],[1,1,1,2,2,3])
 def test_geometry(self):
  by={x['id']:x for x in old['records']}
  for r in new['records']:
   prior=by[r['geometry_reference']]['grid']; g=r['grid']
   self.assertEqual(g,{k:prior[k] for k in g})
   self.assertEqual([x['cells'] for x in r['groups']],[x['cells'] for x in prior['groups']])
   cells=[g['start']]+g['ordinary_block_visual_cells']+g['gate_wall_inferred_cells']+[c for x in r['groups'] for c in x['cells']]
   self.assertEqual(len(cells),len(set(cells)));self.assertTrue(all(1<=n<=g['rows']*g['columns'] for n in cells))
 def test_t6_corroboration(self):
  prior=next(x for x in old['records'] if x['id']=='R7-T6-3')
  def stats(h):return tuple([h['hp'],h['energy'],h['heat'],*h['resistance_e_h_p']])
  for g,n in zip([prior['grid']['groups'][0],prior['grid']['groups'][1],prior['grid']['groups'][3]],new['records'][-1]['groups']):
   self.assertTrue(set(map(stats,n['observed_hud']))<=set(map(stats,g['observed_unit_hud'])))
 def test_rewards_and_cut_totals(self):
  r=[x['reward'] for x in new['records']]
  self.assertEqual([x['best_score'] for x in r],[1300,2550,3831,4986,5852,5867])
  for x,b in zip(r,[3000,5000,7000,9000,10000,12000]):self.assertEqual(x['awarded_gold']*1000,b*1055)
  self.assertEqual(new['leaderboard_totals'][2]['score']-sum(x['best_score'] for x in r[:3]),50)
  self.assertEqual(new['leaderboard_totals'][3]['score']-(new['leaderboard_totals'][2]['score']+r[3]['best_score']+r[4]['best_score']),6)
if __name__=='__main__':unittest.main()
