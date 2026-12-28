"""Public evidence regression tests; no media, game state, or network required."""
import copy
import json
from pathlib import Path
import unittest
import sys

HERE=Path(__file__).resolve()
REPO=HERE.parents[1]
if (REPO/"data"/"raid_video_observations.json").is_file():
    sys.path.insert(0,str(REPO/"scripts"))
    FILES=[("raid_video_observations",REPO/"data/raid_video_observations.json"),
           ("raid_additional_video_observations",REPO/"data/raid_additional_video_observations.json")]
else:
    ROOT=HERE.parents[2]
    sys.path.insert(0,str(HERE.parent))
    FILES=[("raid_video_observations",ROOT/"raid-videos/durable/raid_video_observations.json"),
           ("raid_additional_video_observations",ROOT/"raid-extra/durable/data/raid_additional_video_observations.json")]

from raid_visual_targets import build_catalog, EvidenceError, canonical


class VisualTargetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=[(label,json.loads(path.read_text())) for label,path in FILES]
        cls.catalog=build_catalog(cls.data)

    def variants(self):
        return {(v["round"],v["tier"],v["team"]):v for v in self.catalog["variants"]}

    def test_geometry_and_variant_counts(self):
        d=self.catalog
        self.assertEqual(d["record_count"],22)
        self.assertEqual(len(d["variants"]),20)
        self.assertEqual(len(d["geometry_catalog"]),15)
        self.assertEqual(len(set(g["geometry_id"] for g in d["geometry_catalog"])),15)
        self.assertEqual(len(set(v["variant_id"] for v in d["variants"])),20)
        self.assertFalse(d["activation_supported"])
        self.assertTrue(all(not x["activatable"] for x in d["variants"]))
        self.assertEqual(sum(len(v["observations"]) for v in d["variants"]),22)
        ids={g["geometry_id"] for g in d["geometry_catalog"]}
        for v in d["variants"]:
            self.assertIn(v["geometry_id"],ids)
            self.assertIn(v["geometry_id"].split("-")[-1],v["variant_id"])
            self.assertTrue(v["variant_id"].endswith("-roster-v1-"+v["roster_sha256"]))

    def test_stable_under_record_and_group_reordering(self):
        data=copy.deepcopy(self.data)
        for _,doc in data:
            doc["records"].reverse()
            for x in doc["records"]:
                x["grid"]["groups"].reverse()
                x["grid"]["ordinary_block_visual_cells"].reverse()
                x["grid"]["gate_wall_inferred_cells"].reverse()
                for g in x["grid"]["groups"]:
                    g["cells"].reverse()
                    g["observed_unit_hud"].reverse()
        self.assertEqual(canonical(build_catalog(data[::-1])),canonical(self.catalog))

    def test_no_cross_round_team_dedup(self):
        v=self.variants()
        for a,b in [((1,1,1),(5,1,1)),((1,2,1),(5,2,1)),((1,3,1),(5,3,1)),((1,5,1),(3,5,2)),((1,6,1),(7,6,3))]:
            self.assertEqual(v[a]["geometry_id"],v[b]["geometry_id"])
            self.assertNotEqual(v[a]["variant_id"],v[b]["variant_id"])
            self.assertNotEqual(v[a]["roster_targets"],v[b]["roster_targets"])
            self.assertEqual(v[a]["team"],a[2])
            self.assertEqual(v[b]["team"],b[2])
        self.assertEqual(v[(3,5,2)]["roster_targets"][0]["expected_unit_slots"],2)
        self.assertEqual(v[(7,6,3)]["roster_targets"][0]["expected_unit_slots"],3)

    def test_exact_r1_corroborations(self):
        v=self.variants()
        expected={5:{"R1-T5-1","R1-T5-1-2024"},6:{"R1-T6-1","R1-T6-1-2023"}}
        for tier in (5,6):
            x=v[(1,tier,1)]
            self.assertEqual({o["provenance"]["record_id"] for o in x["observations"]},expected[tier])
            self.assertEqual(len(x["corroborations"]),1)
            checks=x["corroborations"][0]["cell_checks"]
            self.assertEqual(len(checks),4)
            self.assertEqual(sum(s["exact_hud_match"] for c in checks for s in c["samples"]),4 if tier==5 else 3)
            self.assertTrue(all(t["count_complete"] for t in x["roster_targets"]))
            self.assertTrue(all(t["all_resistance_values_observed"] for t in x["roster_targets"]))
            self.assertEqual(len(x["roster_targets"]),4)
        x=v[(1,6,1)]
        tank=next(g for g in x["roster_targets"] if g["cells"]==[23])
        self.assertEqual(tank["hud_samples"][0]["resistance_e_h_p"],[10,10,14])
        self.assertEqual(tank["provenance"]["record_id"],"R1-T6-1-2023")
        # The older record's incomplete resistance stays null, not overwritten.
        old=next(o for o in x["observations"] if o["provenance"]["record_id"]=="R1-T6-1")
        self.assertIsNone(next(g for g in old["groups"] if g["cells"]==[23])["hud_samples"][0]["resistance_e_h_p"])
        self.assertTrue(all(not item["corroborations"] for key,item in v.items() if key not in ((1,5,1),(1,6,1))))

    def test_roster_identity_change_preserves_geometry(self):
        data=copy.deepcopy(self.data)
        rec=next(r for r in data[0][1]["records"] if r["id"]=="R1-T1-1")
        rec["grid"]["groups"][0]["observed_unit_hud"][0]["hp"]+=1
        changed=next(v for v in build_catalog(data)["variants"] if (v["round"],v["tier"],v["team"])==(1,1,1))
        original=self.variants()[(1,1,1)]
        self.assertEqual(original["geometry_id"],changed["geometry_id"])
        self.assertNotEqual(original["roster_sha256"],changed["roster_sha256"])
        self.assertNotEqual(original["variant_id"],changed["variant_id"])
        # Mere changes to source labels/timestamp/prose must not change visual ID.
        data=copy.deepcopy(self.data)
        rec=next(r for r in data[0][1]["records"] if r["id"]=="R1-T1-1")
        rec["grid"]["groups"][0]["visual_family"]="new descriptive prose"
        rec["grid"]["groups"][0]["observed_unit_hud"][0]["seconds"]+=0.1
        changed=next(v for v in build_catalog(data)["variants"] if (v["round"],v["tier"],v["team"])==(1,1,1))
        self.assertEqual(original["variant_id"],changed["variant_id"])

    def test_partial_samples_never_cloned(self):
        x=self.variants()[(4,6,3)]
        group=next(g for g in x["roster_targets"] if len(g["cells"])==6)
        self.assertEqual(group["expected_unit_slots"],18)
        self.assertEqual(len(group["hud_samples"]),2)
        self.assertFalse(group["count_complete"])
        self.assertEqual(group["mapping_scope"],"aggregate_group_unassigned")
        self.assertFalse(x["activatable"])

    def test_invalid_geometry_and_evidence_fail_closed(self):
        def check(mutation):
            data=copy.deepcopy(self.data)
            rec=data[0][1]["records"][0]
            mutation(rec)
            with self.assertRaises(EvidenceError):
                build_catalog(data)
        check(lambda r:r["grid"]["groups"][0]["cells"].append(999))
        check(lambda r:r["grid"]["groups"][0]["cells"].append(r["grid"]["start"]))
        check(lambda r:r["grid"]["ordinary_block_visual_cells"].append(8))
        check(lambda r:r["grid"]["groups"][0]["observed_unit_hud"].clear())
        check(lambda r:r["grid"]["groups"][0]["observed_unit_hud"][0].pop("hp"))
        check(lambda r:r["grid"]["groups"][0]["observed_unit_hud"][0].update(seconds=10000))
        check(lambda r:r.update(source="missing"))

    def test_contradictory_repeated_hud_or_grid_fails(self):
        for change in (
            lambda r:r["grid"]["groups"][0]["observed_unit_hud"][0].update(hp=999),
            lambda r:r["grid"]["groups"][0]["observed_unit_hud"][0].update(resistance_e_h_p=[99,99,99]),
            lambda r:r["grid"]["ordinary_block_visual_cells"].remove(7),
            lambda r:r.update(theme_visual="unrelated"),
        ):
            data=copy.deepcopy(self.data)
            rec=next(r for r in data[0][1]["records"] if r["id"]=="R1-T5-1-2024")
            change(rec)
            with self.assertRaises(EvidenceError):
                build_catalog(data)


if __name__=="__main__":
    unittest.main()
