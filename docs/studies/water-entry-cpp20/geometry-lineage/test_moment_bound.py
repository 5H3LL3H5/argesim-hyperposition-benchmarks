from collections import defaultdict
from fractions import Fraction as F
from itertools import combinations
import unittest
from moment_bound import enclosure,extrema


class MomentBound(unittest.TestCase):
    def test_exact_endpoint(self):
        a,q,m=F(1,16),F(1,8),F(887,16384)
        self.assertEqual(enclosure(a,q), (0,a))
        self.assertEqual(enclosure(a,q,(m,m)),(0,F(1,128)))
        self.assertEqual(extrema(a,q,F(1,128))[1],m)

    def test_complete_retain_and_complete_export(self):
        a,q=F(1,16),F(1,8)
        m=a-a*a/2
        self.assertEqual(enclosure(a,q,(m,m)),(0,0))
        m=a*a/2
        self.assertEqual(enclosure(a,q,(m,m)),(a,a))

    def test_interval_and_reflection(self):
        a,q,m=F(1,16),F(1,8),F(887,16384)
        exact=enclosure(a,q,(m,m))
        uncertain=enclosure(a,q,(m-F(1,1024),m+F(1,1024)),bits=16)
        self.assertLessEqual(uncertain[0],exact[0])
        self.assertGreater(uncertain[1],exact[1])
        self.assertGreater(enclosure(a,q,(a-m,a-m))[1],exact[1])

    def test_no_moment_on_thin_liquid(self):
        a=F(1,10**13)
        self.assertEqual(enclosure(a,F(1,100)),(0,a))

    def test_invalid_and_pure_limits(self):
        with self.assertRaises(ValueError):
            enclosure(F(1,2),F(1,4),(F(1,16),F(1,16)))
        with self.assertRaises(ValueError):
            enclosure(F(1,2),F(1,4),(.25,.25))
        self.assertEqual(enclosure(1,F(1,4),(F(1,2),F(1,2))),(F(1,4),)*2)
        self.assertEqual(enclosure(0,F(1,4),(0,0)),(0,0))

    def test_all_495_microgeometries(self):
        n,j,a=12,3,4
        quant=defaultdict(list)
        for xs in combinations(range(n),a):
            w=F(sum(x<j for x in xs),n)
            m=sum(F(2*x+1,2*n*n) for x in xs)
            quant[w].append(m)
            lo,hi=enclosure(F(a,n),F(j,n),(m,m),bits=12)
            self.assertLessEqual(lo,w)
            self.assertLessEqual(w,hi)
        for w,vals in quant.items():
            self.assertEqual(extrema(F(a,n),F(j,n),w),(min(vals),max(vals)))

if __name__=="__main__":
    unittest.main()
