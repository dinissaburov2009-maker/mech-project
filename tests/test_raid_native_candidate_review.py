"""Public native item and visual target cross-check; no private capture or runtime."""
import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
# In isolated cloud review, use separately materialized public repo catalog.
NATIVE=ROOT if (ROOT/'data/ItemCache-records.zlib').exists() else ROOT.parent/'public-catalog'
sys.path.insert(0,str(ROOT/'scripts'))
from raid_native_candidate_review import load_native,check_one,review

class ReviewTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.native=load_native(NATIVE);cls.data=json.loads((ROOT/'data/raid_native_candidate_public.json').read_text())['records'];cls.ledger={x['id']:x for x in json.loads((ROOT/'data/raid_video_observations.json').read_text())['records']}
 def check(self,r):return check_one(r,self.ledger[r['record_id']],*self.native)
 def test_valid(self):
  a=review(NATIVE,ROOT/'data');self.assertEqual(len(a),2);self.assertEqual([o['expectedKey'] for o in a],['visual-v1:1900001051:f8ee49f9','visual-v1:1900001061:29dbec22']);self.assertTrue(all(not o['activationAllowed'] for o in a));self.assertEqual([len(o['review']) for o in a],[4,4])
 def reject(self,fn):
  r=copy.deepcopy(self.data[0]);fn(r)
  with self.assertRaises((ValueError,KeyError)):self.check(r)
 def test_bad_public_target(self):self.reject(lambda r:r['enemies'][0]['target'].__setitem__(0,741))
 def test_foreign_installed_id(self):self.reject(lambda r:r['enemies'][0]['parts']['torso'].__setitem__(1,23570))
 def test_mismatched_slot(self):self.reject(lambda r:r['enemies'][0]['parts'].__setitem__('topWeapon1',[23270,63710]))
 def test_wrong_native_code(self):self.reject(lambda r:r['native_map_codes_hypothesis'].__setitem__('18','M3'))
 def test_missing_group(self):self.reject(lambda r:r['enemies'].pop())
 def test_foreign_raid_identity(self):self.reject(lambda r:r.__setitem__('candidate_raid_id',468))
 def test_unknown_multiplier(self):self.reject(lambda r:r.__setitem__('multiplier',1))
 def test_unverified_weapon_absent(self):self.reject(lambda r:r['enemies'][0].__setitem__('weapon_evidence',''))
 def test_no_activation(self):self.reject(lambda r:r.__setitem__('activatable',True))
if __name__=='__main__':unittest.main()
