import unittest
from fractions import Fraction as F
from itertools import product
from face_bounds import Sample,audit,neighbor,phase_extent,exclusive_witness


class Bounds(unittest.TestCase):
    def test_subset(self):
        self.assertEqual(phase_extent(F(3,4),F(1,2)),(F(1,4),F(1,2)))
        self.assertEqual(phase_extent(0,F(1,2)),(0,0))
        self.assertEqual(phase_extent(1,F(1,2)),(F(1,2),F(1,2)))
        with self.assertRaises(ValueError):
            phase_extent(1,F(3,2))

    def test_periodic(self):
        self.assertEqual(neighbor((0,2,1),3,0,-1),(2,2,1))
        self.assertEqual(neighbor((0,2,1),3,1,1),(0,0,1))

    def test_diagonal_cannot_directly_supply_liquid(self):
        d={p:Sample(F(0),(0,0,0)) for p in product(range(3),repeat=3)}
        d[0,0,0]=Sample(F(1,32),(F(1,8),0,0))
        d[2,0,0]=Sample(F(1,64),(F(1,8),0,0))
        d[2,2,0]=Sample(F(1),(0,0,0))
        rows,limits,gcl=audit(d,3,(0,0,0))
        self.assertEqual(gcl,0)
        self.assertEqual(limits,(F(0),F(3,64)))
        self.assertEqual(rows[0][5],F(1,64))
        self.assertEqual(rows[1][5],F(1,32))

    def test_disjoint_witness(self):
        self.assertEqual(exclusive_witness(F(1,64),(F(1,4),F(1,4),F(1,4))),
                         (F(27,64),(F(9,64),)*3))
        with self.assertRaises(ValueError):
            exclusive_witness(F(1,2),(F(1,4),F(1,4),F(1,4)))

if __name__=="__main__":
    unittest.main()
