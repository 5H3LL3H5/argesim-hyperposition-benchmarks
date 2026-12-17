import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from m72_exact_join import join


class TestExactJoin(unittest.TestCase):
    def setUp(self):
        self.mapping = dict(case="B-I", view="side", mapping_id="fixture",
                            reference="simulation_time_at_frame_1020_s", t0_s="1/8")
        self.manifest = dict(case="B-I", view="side", time_unit="s",
                             state_kind="solver_output", states=[])

    def test_exact_native_outputs_and_missing_gaps(self):
        self.manifest["states"] = [
            dict(t_s="0.125", state_id="a"),
            dict(t_s="0.12624999999", state_id="near-miss"),
            dict(t_s="51/400", state_id="c"),
            dict(t_s="0.275", state_id="z"),
        ]
        for row in join("B-I", 150, self.mapping, self.manifest)["frames"]:
            self.assertEqual(row["state_id"], {0: "a", 2: "c", 120: "z"}.get(row["step"]))

    def test_side_only_either_input(self):
        for bad in (self.mapping, self.manifest):
            with self.subTest(bad=bad):
                bad["view"] = "top"
                with self.assertRaises(ValueError):
                    join("B-I", 150, self.mapping, self.manifest)
                bad["view"] = "side"

    def test_no_case_or_scenario_swap(self):
        with self.assertRaises(ValueError):
            join("B-II", 160, self.mapping, self.manifest)
        with self.assertRaises(ValueError):
            join("B-I", 160, self.mapping, self.manifest)

    def test_duplicate_rational_timestamp(self):
        self.manifest["states"] = [dict(t_s="1/8", state_id="a"), dict(t_s="0.125", state_id="b")]
        with self.assertRaises(ValueError):
            join("B-I", 150, self.mapping, self.manifest)

    def test_duplicate_state_id(self):
        self.manifest["states"] = [dict(t_s="0", state_id="a"), dict(t_s="1", state_id="a")]
        with self.assertRaises(ValueError):
            join("B-I", 150, self.mapping, self.manifest)

    def test_no_float_timestamps(self):
        self.mapping["t0_s"] = 0.125
        with self.assertRaises(ValueError):
            join("B-I", 150, self.mapping, self.manifest)

    def test_second_case_duration(self):
        self.mapping["case"] = self.manifest["case"] = "B-II"
        self.manifest["states"] = [dict(t_s="0.285", state_id="end")]
        result = join("B-II", 160, self.mapping, self.manifest)
        self.assertEqual(result["frames"][-1]["state_id"], "end")
        self.assertFalse(result["verified_synchronization"])

    def test_cli_no_native_data(self):
        with tempfile.TemporaryDirectory() as d:
            paths = [Path(d) / n for n in ("anchor.json", "states.json")]
            for p, obj in zip(paths, (self.mapping, self.manifest)):
                p.write_text(json.dumps(obj), encoding="utf-8")
            cmd = [sys.executable, "-B", "m72_exact_join.py", "B-I", "150", *map(str, paths)]
            c = subprocess.run(cmd, check=True, capture_output=True, text=True)
            data = json.loads(c.stdout)
            self.assertEqual(data["matched_export_frames"], 0)
            self.assertEqual(data["missing_export_frames"], 157)
            self.assertFalse(data["final_film_validation"])
            self.mapping["view"] = "top"
            paths[0].write_text(json.dumps(self.mapping), encoding="utf-8")
            bad = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, "")


if __name__ == "__main__":
    unittest.main()
