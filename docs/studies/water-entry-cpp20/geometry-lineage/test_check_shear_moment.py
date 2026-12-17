import random
import unittest
from fractions import Fraction as F
from exact_lineage import Parcel
from exact_shear import Band,Trail
from check_shear_moment import verify


def liquid(a,b,low=0,high=1,axis=0):
    left=[1,low,0];right=[2,high,1]
    left[axis]=a;right[axis]=b
    return Parcel("water",tuple(left),tuple(right))


class ShearMoment(unittest.TestCase):
    def test_equal_moment_disagrees_on_actual_export(self):
        # Both sets center at 1.5, area 1/4, one has a small piece at the face.
        a=[liquid(F(11,8),F(13,8))]
        b=[liquid(1,F(9,8)),liquid(F(15,8),2)]
        bands=[Band(0,1,F(1,8))]
        amounts=[]
        for parts in (a,b):
            self.assertEqual(sum(p.vol for p in parts),F(1,4))
            self.assertEqual(sum(p.moments()[0] for p in parts),F(3,8))
            _,r,n=verify([Trail(i,(1,0,0),p) for i,p in enumerate(parts)],0,1,bands,(4,1,1))
            self.assertEqual(n,1)
            amounts.append(sum(r.values()))
        self.assertEqual(amounts,[0,F(1,8)])

    def test_two_directions_and_thin_fragments(self):
        eps=F(1,2**42)
        p=[liquid(2-eps,2,0,F(1,2)), liquid(1,1+eps,F(1,2),1)]
        _,r,n=verify([Trail(i,(1,0,0),x) for i,x in enumerate(p)],0,1,
                           [Band(0,F(1,2),F(1,8)),Band(F(1,2),1,-F(1,8))],(4,1,1))
        self.assertEqual(n,2)
        self.assertEqual(list(r.values()),[eps/2,eps/2])
        self.assertEqual({key[1] for key in r},{(0,0,0),(2,0,0)})

    def test_64_seeded_disjoint_fixtures(self):
        rng=random.Random(67)
        cells=0
        for _ in range(64):
            cut=sorted(rng.sample(range(17),8))
            p=[liquid(1+F(a,16),1+F(b,16)) for a,b in zip(cut[::2],cut[1::2])]
            ds=[F(rng.choice([x for x in range(-7,8) if x]),16) for _ in range(2)]
            _,_,n=verify([Trail(i,(1,0,0),x) for i,x in enumerate(p)],0,1,
                        [Band(0,F(1,2),ds[0]),Band(F(1,2),1,ds[1])],(4,1,1))
            cells+=n
        self.assertEqual(cells,128)

    def test_reject_multi_cell_normalization(self):
        with self.assertRaises(ValueError):
            verify([],0,1,[Band(0,2,0)],(4,2,1))

if __name__=="__main__":
    unittest.main()
