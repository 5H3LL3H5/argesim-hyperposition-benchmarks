"""Small exact unit-cell clipping fixture with preserved source provenance.

Only global affine TRANSLATION on a finite Cartesian box, no periodic wrap.
Not a remap for spatially varying velocity and not a curvature estimator.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from math import floor, ceil, prod
from collections import defaultdict


@dataclass(frozen=True)
class Parcel:
    label: str
    lo: tuple
    hi: tuple

    def __post_init__(self):
        if not (isinstance(self.label,str) and self.label
                and len(self.lo)==len(self.hi)==3
                and all(type(z) in (F,int) for z in (*self.lo,*self.hi))
                and all(lo<hi for lo,hi in zip(self.lo,self.hi))):
            raise ValueError("invalid exact phase parcel")

    @property
    def vol(self):
        return prod(F(b-a) for a,b in zip(self.lo,self.hi))

    def moments(self):
        return tuple(self.vol*F(a+b,2) for a,b in zip(self.lo,self.hi))


@dataclass(frozen=True)
class Piece:
    source_index: int
    source_cell: tuple
    target_cell: tuple
    geometry: Parcel


def occupied_cell(p):
    x=tuple(floor(q) for q in p.lo)
    if any(b>i+1 for b,i in zip(p.hi,x)):
        raise ValueError("input parcels must already be split on cell boundaries")
    return x


def validate_nonoverlap(index):
    for group in index.values():
        for i,p in enumerate(group):
            for q in group[i+1:]:
                if all(max(a,b)<min(c,d) for a,b,c,d in zip(p.lo,q.lo,p.hi,q.hi)):
                    raise ValueError("two geometric phase parcels overlap")


def translate(parcels, displacement, dims=(4,4,4), *, max_pieces=10000):
    if (len(dims)!=3 or len(displacement)!=3 or type(max_pieces) is not int
            or not 1<=max_pieces<=10000
            or any(type(n) is not int or not 1<=n<=1000 for n in dims)
            or any(type(d) not in (int,F) or abs(d)>1 for d in displacement)):
        raise ValueError("outside supported exact translation fixture")
    # Reject an oversized iterable before retaining an unbounded price.
    phase=[]
    src=defaultdict(list)
    for p in parcels:
        if len(phase)==max_pieces:
            raise ValueError("source fixture budget exceeded")
        if not isinstance(p,Parcel):
            raise ValueError("source geometry/provenance required")
        if any(a<0 or b>n for a,b,n in zip(p.lo,p.hi,dims)):
            raise ValueError("source outside finite domain")
        src[occupied_cell(p)].append(p)
        phase.append(p)
    validate_nonoverlap(src)
    pieces=[]
    dst=defaultdict(list)
    for i,p in enumerate(phase):
        lo=tuple(F(a)+d for a,d in zip(p.lo,displacement))
        hi=tuple(F(b)+d for b,d in zip(p.hi,displacement))
        if any(a<0 or b>n for a,b,n in zip(lo,hi,dims)):
            raise ValueError("translated parcel leaves finite domain")
        vv=F(0);mom=[F(0)]*3
        for cell in product(*(range(floor(a),ceil(b)) for a,b in zip(lo,hi))):
            l=tuple(max(a,F(c)) for a,c in zip(lo,cell))
            r=tuple(min(b,F(c+1)) for b,c in zip(hi,cell))
            if len(pieces)==max_pieces:
                raise ValueError("target fixture budget exceeded")
            g=Parcel(p.label,l,r)
            pieces.append(Piece(i,occupied_cell(p),cell,g))
            dst[cell].append(g)
            vv+=g.vol
            for j,m in enumerate(g.moments()):
                mom[j]+=m
        if vv!=p.vol or any(m!=prev+p.vol*d for m,prev,d in zip(mom,p.moments(),displacement)):
            raise ValueError("per-source volume or moment does not close exactly")
    validate_nonoverlap(dst)
    return tuple(pieces)
