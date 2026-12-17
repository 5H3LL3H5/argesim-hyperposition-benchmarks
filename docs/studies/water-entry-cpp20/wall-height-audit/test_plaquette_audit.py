from fractions import Fraction as F
import unittest
from plaquette_audit import circulation_bound,plaquettes


class Cycles(unittest.TestCase):
    def test_exact_unequal_density(self):
        b=[F(1),F(1,2),F(1,4),F(1,8)];q=[1,2,-1,-2]
        self.assertNotEqual(sum(u*v for u,v in zip(q,b)),0)
        self.assertEqual(circulation_bound([((x,x),v) for x,v in zip(q,b)],F(1)),((0,0),0))
        q[0]+=F(1,8)
        self.assertEqual(circulation_bound([((x,x),v) for x,v in zip(q,b)],F(1)),((F(1,8),)*2,F(1,960)))

    def test_indeterminate_is_not_certified(self):
        self.assertIsNone(circulation_bound([((0,0),F(1)),(None,F(1))],F(1)))
        self.assertEqual(circulation_bound([((-1,1),F(1)),((0,0),F(1))],F(1))[1],0)

    def test_interval_remains_nonzero(self):
        self.assertEqual(circulation_bound([((1,2),F(1)),((0,1),F(1))],F(2)),((1,3),2))

    def test_enumeration_outside_and_shared(self):
        results=list(plaquettes(3,[(0,1),(1,4)]))
        self.assertEqual(sum((where==((0,0,0),0,1)) for where,_ in results),1)
        for _,loop in results:
            self.assertEqual(sorted(l for l,_ in loop),sorted(r for _,r in loop))
        with self.assertRaises(ValueError):
            list(plaquettes(3,[(2,3)]))

if __name__=="__main__":
    unittest.main()
