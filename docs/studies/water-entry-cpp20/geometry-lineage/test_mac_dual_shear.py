import random
import unittest
from collections import defaultdict
from fractions import Fraction as F
from mac_dual_shear import remap


def raster(start,n,strips,u,sub=16):
    # Independent counting oracle: center points on an exactly fitted fine lattice.
    before,after,p=([F(0)]*n for _ in range(3))
    face=defaultdict(F)
    volume_flux=defaultdict(F)
    for k,(h,d,line) in enumerate(strips):
        for m in range(n*sub):
            x=F(2*m+1,2*sub)
            rho=next(rho for l,r,rho in line if l<=x<r)
            a=(x-start)//1
            b=(x+d-start)//1
            v=F(h,sub)
            before[a%n]+=v*rho
            after[b%n]+=v*rho
            p[b%n]+=v*rho*u[a%n]
            if a!=b:
                key=(max(a,b)%n,1 if b>a else -1,k)
                face[key]+=v*rho
                volume_flux[key]+=v
    return before,after,p,dict(face),dict(volume_flux)


class Dual(unittest.TestCase):
    def test_exact_oracle_128(self):
        rand=random.Random(67)
        for _ in range(128):
            n=3
            heights=(F(1,4),F(3,4))
            strips=[]
            for h in heights:
                cuts=[0,*sorted(rand.sample(range(1,16*n),5)),16*n]
                strips.append((h,F(rand.randrange(-15,16),16),
                    [(F(a,16),F(b,16),rand.choice((1,1000)))
                     for a,b in zip(cuts,cuts[1:])]))
            u=[rand.randrange(-4,5) for _ in range(n)]
            for offset in (0,F(1,2)):
                self.assertEqual(remap(offset,n,strips,u),raster(offset,n,strips,u))

    def test_cancelled_volume_is_not_cancelled_mass(self):
        n=4
        strips=[(F(1,2),F(1,4),[(0,n,1000)]),
                (F(1,2),-F(1,4),[(0,n,1)])]
        before,after,p,f,v=remap(F(1,2),n,strips,[3]*n)
        for j in range(n):
            self.assertEqual(v[j,1,0]-v[j,-1,1],0)
            self.assertEqual(f[j,1,0]-f[j,-1,1],F(999,8))
        self.assertEqual(before,after)
        self.assertEqual(p,[q*3 for q in after])

    def test_coarse_averaging_is_not_geometric_integration(self):
        # Both primal arrays equal, moving water intra-cell changes dual mass.
        left=[(1,0,[(0,F(1,4),1000),(F(1,4),3,1)])]
        right=[(1,0,[(0,F(3,4),1),(F(3,4),1,1000),(1,3,1)])]
        u=[2,2,2]
        self.assertEqual(remap(0,3,left,u)[0],remap(0,3,right,u)[0])
        a=remap(F(1,2),3,left,u)[0]
        b=remap(F(1,2),3,right,u)[0]
        self.assertEqual(a[0],1)
        self.assertEqual(b[0],F(1003,4))

    def test_dual_local_mass_flux(self):
        strips=[(1,F(1,4),[(0,F(3,4),1),(F(3,4),1,1000),(1,3,1)])]
        old,new,_,f,_=remap(F(1,2),3,strips,[1,2,3])
        for i in range(3):
            self.assertEqual(new[i]-old[i],f.get((i,1,0),0)-f.get(((i+1)%3,1,0),0))

    def test_reject_incomplete_or_ambiguous(self):
        for strips in ([(F(1,2),0,[(0,3,1)])],[(1,0,[(0,1,1),(F(1,2),3,1000)])],
                       [(1,0,[(0,2,1)])],[(1,1,[(0,3,1)])]):
            with self.assertRaises(ValueError):
                remap(F(1,2),3,strips,[1,1,1])


if __name__ == "__main__":
    unittest.main()
