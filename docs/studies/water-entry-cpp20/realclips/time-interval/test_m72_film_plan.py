import unittest
from m72_film_plan import film_plan


class FilmPlanTest(unittest.TestCase):
    def test_locked_scenarios(self):
        for case, bounds, profiles in [("B-I",[133,179],[133,150,179]),
                                       ("B-II",[148,192],[148,150,160,167,192])]:
            p=film_plan(case)
            self.assertEqual(p["duration_band_ms"],bounds)
            self.assertEqual(p["scenarios_ms"],profiles)
            self.assertEqual(p["frames"][-1]["scenarios_ms"],{str(t):t for t in profiles})
            self.assertTrue(p["allowed_to_render_when_simulation_available"])
            self.assertFalse(p["verified_synchronization"])
            self.assertFalse(p["final_film_validation"])

    def test_native_picture_order(self):
        rows=film_plan("B-II")["frames"]
        self.assertEqual([x["frame"] for x in rows],list(range(1020,1177)))
        self.assertEqual(sum(a["step"]==b["step"] for a,b in zip(rows,rows[1:])),36)
        self.assertLess(rows[0]["impact_max_ms"],0)
        self.assertGreater(rows[-1]["impact_min_ms"],0)
        for a,b in zip(rows,rows[1:]):
            self.assertLessEqual(a["elapsed_min_ms"],b["elapsed_min_ms"])
            if a["step"]==b["step"]:
                self.assertEqual(a["scenarios_ms"],b["scenarios_ms"])


if __name__=="__main__":
    unittest.main()
