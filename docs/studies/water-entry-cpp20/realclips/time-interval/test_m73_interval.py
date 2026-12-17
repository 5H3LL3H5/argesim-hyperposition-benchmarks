import unittest
from m73_interval import cadence, envelope


class Intervals(unittest.TestCase):
    def test_full_windows(self):
        for case, bounds in {"B-I": (133, 179), "B-II": (148, 192)}.items():
            d = envelope(case, 1020, 1176)
            self.assertEqual((d["min_ms"], d["max_ms"]), bounds)
            self.assertFalse(d["eligible_for_final_film_validation"])
            self.assertFalse(d["absolute_camera_time_verified"])

    def test_cadence_repeats(self):
        k = [cadence(n) for n in range(1020, 1177)]
        self.assertEqual((k[0], k[-1]), (9, 129))
        diffs = [b-a for a,b in zip(k,k[1:])]
        self.assertEqual((diffs.count(0),diffs.count(1)), (36,120))
        i = diffs.index(0)+1020
        self.assertEqual(envelope("B-I", i,i+1)["max_ms"], 0)

    def test_signed_contact_window(self):
        d = envelope("B-II", 1020,1020,reference="impact")
        self.assertAlmostEqual(d["min_ms"], -32*192/120)
        self.assertAlmostEqual(d["max_ms"], -26*148/120)
        d = envelope("B-II", 1175,1176,reference="impact")
        self.assertGreater(d["min_ms"],0)
        self.assertLess(d["min_ms"],d["max_ms"])

    def test_scope_and_order(self):
        for args in [("B-I", 1020,1177),("B-I",1021,1020),("B-II",1020,1176,"top"),
                     ("B-X",1020,1176),("B-I",1020.,1176),("B-I",1020,1176,"side","raw")]:
            with self.assertRaises(ValueError):
                envelope(*args)


if __name__ == "__main__":
    unittest.main()
