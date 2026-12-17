import unittest
from width_audit import curvature,closure,scan


class Width(unittest.TestCase):
    def test_horizontal_and_tilted_planes(self):
        for H in ([.3]*9,[i*.1+j*.2 for j in (-1,0,1) for i in (-1,0,1)]):
            self.assertAlmostEqual(curvature(H,1),0.)

    def test_paraboloid_vertex(self):
        H=[-.25*(i*i+j*j) for j in (-1,0,1) for i in (-1,0,1)]
        self.assertAlmostEqual(curvature(H,1),1.)

    def test_endpoint_and_reversal(self):
        self.assertEqual(closure([1,.5,0]),0.)
        self.assertEqual(closure([1,.25,.5,0]),.25)
        self.assertEqual(closure([.875,.125,.0625]),.125)

    def test_scan_plane(self):
        n=8;a=tuple(1. if x<4 else .5 if x==4 else 0. for z in range(n) for y in range(n) for x in range(n))
        fits=scan(a,n,(4,4,4),0.)
        self.assertTrue(fits)
        self.assertTrue(all(d==0 and sign==1 and k==0. for d,sign,l,r,e,k in fits))
        self.assertFalse(scan(a,n,(4,4,0),0.))

if __name__=="__main__":
    unittest.main()
