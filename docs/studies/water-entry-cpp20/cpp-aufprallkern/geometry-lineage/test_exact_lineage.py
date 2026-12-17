from fractions import Fraction as F
import unittest
from exact_lineage import Parcel, translate


def interval(label,a,b):
    return Parcel(label,(F(a),1,1),(F(b),2,2))


class Lineage(unittest.TestCase):
    def test_equal_observables_different_exports(self):
        one=[interval("central","1/4","3/4")]
        two=[interval("left",0,"1/4"),interval("right","3/4",1)]
        for f in (lambda p:p.vol,*(lambda p,j=j:p.moments()[j] for j in range(3))):
            self.assertEqual(sum(map(f,one)),sum(map(f,two)))
        for src,expected in ((one,0),(two,F(1,8))):
            parts=translate(src,(F(1,8),0,0))
            self.assertEqual(sum(p.geometry.vol for p in parts if p.target_cell[0]==1),expected)
            if expected:
                self.assertEqual({p.geometry.label for p in parts if p.target_cell[0]==1},{"right"})
    def test_eight_disjoint_octants(self):
        p=Parcel("corner",(F(5,4),)*3,(F(7,4),)*3)
        pieces=translate([p],(F(1,2),)*3)
        self.assertEqual(len(pieces),8)
        self.assertEqual({a.geometry.vol for a in pieces},{F(1,64)})
        self.assertEqual({a.source_cell for a in pieces},{(1,1,1)})
        self.assertEqual(len({a.target_cell for a in pieces}),8)
    def test_reverse_transport_moments(self):
        p=Parcel("corner",(F(5,4),)*3,(F(7,4),)*3)
        q=(F(1,2),F(-1,2),F(1,2))
        a=translate([p],q)
        b=translate([x.geometry for x in a],tuple(-d for d in q))
        self.assertEqual({x.target_cell for x in b},{(1,1,1)})
        self.assertEqual(sum(x.geometry.vol for x in b),p.vol)
        for j in range(3):
            self.assertEqual(sum(x.geometry.moments()[j] for x in b),p.moments()[j])
    def test_thin_phase_has_exact_lineage(self):
        width=F(137146859578284,10**27)
        p=interval("thin",1-width,1)
        out=translate([p],(width/2,0,0))
        self.assertEqual([x.geometry.vol for x in out],[width/2,width/2])
        self.assertEqual({x.geometry.label for x in out},{"thin"})
    def test_touch_does_not_make_a_bridge(self):
        src=[interval("a",0,"1/4"),interval("b","1/4","5/8")]
        out=translate(src,(F(1,8),0,0))
        self.assertEqual([x.geometry.label for x in out],["a","b"])
    def test_overlap_rejected(self):
        with self.assertRaisesRegex(ValueError,"overlap"):
            translate([interval("a",0,"1/4"),interval("bad","1/8","3/8")],(0,0,0))
    def test_outside_and_unsplit_rejected(self):
        for p,q in [(interval("x",0,"1/2"),(-1,0,0)),
                    (interval("x","1/2","3/2"),(0,0,0))]:
            with self.assertRaises(ValueError):
                translate([p],q)
    def test_budget_rejected(self):
        with self.assertRaisesRegex(ValueError,"target fixture budget"):
            translate([interval("p","3/4",1)],(F(1,8),0,0),max_pieces=1)


if __name__=="__main__":
    unittest.main()
