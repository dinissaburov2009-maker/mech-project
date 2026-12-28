import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from raid_r1_t2_t3_candidate_review import materialize,review,SPECS
from raid_native_candidate_review import load_native,key_for

class Raid23(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.native=load_native(ROOT)
  cls.records={r['id']:r for r in json.loads((ROOT/'data/raid_video_observations.json').read_text())['records']}
  cls.results={k:materialize(cls.records[k],v,*cls.native) for k,v in SPECS.items()}
 def run_case(self,key,change=None,change_spec=None):
  r=copy.deepcopy(self.records[key]);s=copy.deepcopy(SPECS[key]);
  if change:change(r)
  if change_spec:change_spec(s)
  return materialize(r,s,*self.native)
 def test_counts_keys(self):
  self.assertEqual(list(self.results),['R1-T2-1','R1-T3-1'])
  for key,expected,encounters in [('R1-T2-1','visual-v1:1900001021:c916f584',5),('R1-T3-1','visual-v1:1900001031:f847709d',6)]:
   x=self.results[key];self.assertEqual(x['expectedKey'],expected);self.assertEqual(key_for(x['candidate']),expected);self.assertFalse(x['activationAllowed']);self.assertEqual(sum(r['mapCount'] for r in x['candidate']['rosters']),encounters)
 def test_hud_observed_fields_only(self):
  all_groups=[]
  for x in self.results.values():
   for e in x['review']:
    self.assertTrue(e['not_capture_equivalent']);self.assertLessEqual(e['weight'],1000)
    self.assertTrue(all(a is None or a==b for a,b in zip(e['observed_hud'],e['candidate_hud'])));all_groups.append(e)
  self.assertEqual(sum(v is None for e in all_groups for v in e['observed_hud']),6)
  self.assertEqual(sum(len(e['cells']) for e in all_groups),11)
 def test_reject_changed_observed_hp(self):
  with self.assertRaises(ValueError):self.run_case('R1-T2-1',lambda r:r['grid']['groups'][0]['observed_unit_hud'][0].__setitem__('hp',217))
 def test_reject_changed_observed_resist(self):
  with self.assertRaises(ValueError):self.run_case('R1-T3-1',lambda r:r['grid']['groups'][1]['observed_unit_hud'][0].__setitem__('resistance_e_h_p',[1,3,3]))
 def test_no_resistance_invented_for_partial_source(self):
  x=self.results['R1-T2-1'];self.assertEqual(x['review'][0]['observed_hud'][3:],[None]*3);self.assertEqual(x['review'][1]['observed_hud'][3:],[None]*3)
 def test_reject_overlap(self):
  with self.assertRaises(ValueError):self.run_case('R1-T3-1',lambda r:r['grid']['groups'][0]['cells'].append(r['grid']['start']))
 def test_reject_wrong_multiplier(self):
  with self.assertRaises(ValueError):self.run_case('R1-T3-1',change_spec=lambda s:s.__setitem__('scale',2))
 def test_reject_wrong_role(self):
  dummy=('TK','M1',24727,24127,[],{'sideWeapon1':15587})
  with self.assertRaises(ValueError):self.run_case('R1-T2-1',change_spec=lambda s:s['roles'].__setitem__(0,dummy))
 def test_repeat_identity_hypothesis(self):
  for x in self.results.values():
   for g in x['review']:
    self.assertIn('hypothesis',g['all_cell_equal']);self.assertEqual(g['weapon_identity'],'unverified candidate')
if __name__=='__main__':unittest.main()
