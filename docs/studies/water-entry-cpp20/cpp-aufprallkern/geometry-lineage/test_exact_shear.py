from fractions import Fraction as F
import unittest
from exact_lineage import Parcel, occupied_cell
from exact_shear import shear, Band, Trail


def initial(i,l,r):
    p=Parcel(f"phase-{i}",l,r)
    return Trail(i,occupied_cell(p),p)


class Shear(unittest.TestCase):
    def setUp(self):
        self.p=initial(0,(F(3,2),F(3,2),F(3,2)),(2,2,2))
        self.b=(Band(0,F(7,4),F(1,4)),Band(F(7,4),4,F(-1,4)))

    def test_straddling_band_face_receipt(self):
        out,r=shear([self.p],0,1,self.b)
        self.assertEqual(len(out),3)
        self.assertEqual(sum(r.values()),F(1,32))
        self.assertEqual(next(iter(r)),((1,1,1),(2,1,1),0,"phase-0"))
        self.assertEqual(sum(p.parcel.vol for p in out),F(1,8))
        self.assertEqual({p.original_cell for p in out},{(1,1,1)})

    def test_inverse_conserves_origin_and_moments(self):
        a,_=shear([self.p],0,1,self.b)
        b,_=shear(a,0,1,[Band(q.low,q.high,-q.shift) for q in self.b])
        self.assertEqual({p.origin for p in b},{0})
        self.assertEqual({occupied_cell(p.parcel) for p in b},{(1,1,1)})
        self.assertEqual(sum(p.parcel.vol for p in b),self.p.parcel.vol)
        for j in range(3):
            self.assertEqual(sum(p.parcel.moments()[j] for p in b),self.p.parcel.moments()[j])

    def test_shears_need_declared_sequence(self):
        a,_=shear([self.p],0,1,self.b)
        ab,_=shear(a,1,0,self.b)
        b,_=shear([self.p],1,0,self.b)
        ba,_=shear(b,0,1,self.b)
        self.assertEqual(sum(q.parcel.vol for q in ab),sum(q.parcel.vol for q in ba))
        self.assertNotEqual(sorted((q.parcel.lo,q.parcel.hi) for q in ab),
                            sorted((q.parcel.lo,q.parcel.hi) for q in ba))
        self.assertEqual({q.origin for q in ab},{0})
        self.assertEqual({len(q.hops) for q in ab},{2})

    def test_small_volume_is_not_discarded(self):
        w=F(137146859578284,10**27)
        p=initial(7,(2-w,1,1),(2,2,2))
        out,r=shear([p],0,1,(Band(0,4,w/2),))
        self.assertEqual(sum(r.values()),w/2)
        self.assertEqual({q.parcel.vol for q in out},{w/2})
        self.assertEqual({q.origin for q in out},{7})

    def test_no_invented_signed_face_balance(self):
        p=initial(0,(F(7,4),F(3,2),1),(2,2,2))
        q=initial(1,(2,1,1),(F(9,4),F(3,2),2))
        out,r=shear([p,q],0,1,(Band(0,F(3,2),F(-1,4)),Band(F(3,2),4,F(1,4))))
        lo,hi=(1,1,1),(2,1,1)
        self.assertEqual(r,{(lo,hi,0,"phase-0"):F(1,8),(hi,lo,1,"phase-1"):F(1,8)})
        self.assertEqual(sum(+v if key[0]==lo else -v for key,v in r.items()),0)
        self.assertEqual(sum(r.values()),sum(v.parcel.vol for v in out))

    def test_incomplete_or_conflicting_bands_rejected(self):
        for bands in ((Band(0,1,0),Band(2,4,0)),(Band(0,2,0),Band(1,4,0))):
            with self.assertRaisesRegex(ValueError,"partition"):
                shear([self.p],0,1,bands)

    def test_limits_and_overlap_rejected(self):
        with self.assertRaisesRegex(ValueError,"overlap"):
            shear([self.p,self.p],0,1,self.b)
        with self.assertRaisesRegex(ValueError,"budget"):
            shear([self.p],0,1,self.b,max_pieces=1)


if __name__=="__main__":
    unittest.main()
