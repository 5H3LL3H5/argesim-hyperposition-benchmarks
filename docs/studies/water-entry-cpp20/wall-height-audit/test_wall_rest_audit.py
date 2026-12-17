import math
import unittest
from wall_rest_audit import candidates,wall_k


class Wall(unittest.TestCase):
    def test_plane_matching_contact_angle(self):
        for theta in (68,120):
            c=math.cos(math.radians(theta))
            dz=-c/math.sqrt(1-c*c)*math.hypot(1,.125)
            first=[.5+i*.125 for i in (-2,-1,0,1,2)]
            second=[x+dz for x in first]
            for sl in (slice(None),slice(1,4)):
                self.assertAlmostEqual(wall_k(first[sl],second[sl],1,c),0,places=13)

    def test_separated_fronts_rejected(self):
        n=8
        a=tuple(float(x<3 or x>4) if x!=3 else .5
                for z in range(n) for y in range(n) for x in range(n))
        # The second front appears within the 3 columns on one strip.
        # Prevent choosing a short window by placing the second front
        # immediately beyond the interface in one adjacent column.
        a=list(a)
        for z in (0,1):
            for x in range(4,n):
                a[(z*n+3)*n+x]=1.
        for wid in (False,True):
            self.assertFalse(any(d==0 and sign==1 for d,sign,*_ in
                                 candidates(a,n,(3,4,0),1e-18,wid)))

    def test_thin_lamella_no_pure_liquid_endpoint(self):
        n=8
        a=tuple(.25 if x==3 else 0. for z in range(n) for y in range(n) for x in range(n))
        for wid in (False,True):
            self.assertFalse(candidates(a,n,(3,4,0),1e-18,wid))
