"""Conservative piecewise-constant shear control with shared geometric faces."""
from dataclasses import dataclass
from fractions import Fraction as F
from collections import defaultdict

from exact_lineage import Parcel, occupied_cell, translate, validate_nonoverlap


@dataclass(frozen=True)
class Band:
    low: F
    high: F
    shift: F

    def __post_init__(self):
        if (any(type(x) not in (int,F) for x in (self.low,self.high,self.shift))
                or self.high<=self.low or abs(self.shift)>1):
            raise ValueError("invalid exact band")


@dataclass(frozen=True)
class Trail:
    origin: int
    original_cell: tuple
    parcel: Parcel
    hops: tuple=()


def shear(trails, axis, control, bands, dims=(4,4,4), *, max_pieces=10000):
    if (type(axis) is not int or type(control) is not int or
            not (0<=axis<3 and 0<=control<3 and axis!=control) or
            type(max_pieces) is not int or not 1<=max_pieces<=10000 or len(dims)!=3 or
            any(type(n) is not int or not 1<=n<=1000 for n in dims)):
        raise ValueError("invalid shear layout")
    bands=tuple(bands)
    if (not bands or any(not isinstance(b,Band) for b in bands) or
            bands[0].low!=0 or bands[-1].high!=dims[control] or
            any(left.high!=right.low for left,right in zip(bands,bands[1:]))):
        raise ValueError("bands must partition the control axis")
    groups=defaultdict(list)
    clipped=[]
    for p in trails:
        if len(clipped)>=max_pieces:
            raise ValueError("shear input budget")
        x=p.parcel
        p_cell=occupied_cell(x)
        if any(lo<0 or hi>n for lo,hi,n in zip(x.lo,x.hi,dims)):
            raise ValueError("unscoped input parcel")
        groups[p_cell].append(x)
        clipped.append((p,p_cell))
    validate_nonoverlap(groups)

    split_by_band=[[] for b in bands]
    clipped_count=0
    for p,owner in clipped:
        x=p.parcel
        sum_vol=F(0);sum_mom=[F(0)]*3
        for bi,b in enumerate(bands):
            low=max(x.lo[control],b.low);high=min(x.hi[control],b.high)
            if low>=high:
                continue
            if clipped_count==max_pieces:
                raise ValueError("shear clipping budget")
            l=list(x.lo);r=list(x.hi)
            l[control]=low;r[control]=high
            g=Parcel(x.label,tuple(l),tuple(r))
            split_by_band[bi].append((p,owner,g))
            clipped_count+=1
            sum_vol+=g.vol
            for j,m in enumerate(g.moments()):
                sum_mom[j]+=m
        if sum_vol!=x.vol or tuple(sum_mom)!=x.moments():
            raise ValueError("band partition changed the input")

    ans=[]
    by_target=defaultdict(list)
    receipt=defaultdict(F)
    for bi,b in enumerate(bands):
        group=split_by_band[bi]
        if not group:
            continue
        if len(ans)==max_pieces:
            raise ValueError("shear output budget")
        d=[F(0)]*3;d[axis]=b.shift
        result=translate((g for _,_,g in group),tuple(d),dims,max_pieces=max_pieces-len(ans))
        for step in result:
            prior,old,g=group[step.source_index]
            dest=step.target_cell
            if any(old[j]!=dest[j] for j in range(3) if j!=axis):
                raise ValueError("shear crossed a transverse face")
            if not (b.low<=step.geometry.lo[control]<step.geometry.hi[control]<=b.high):
                raise ValueError("mapped parcel changed bands")
            if dest!=old:
                # The single shared receipt has orientation old -> dest.
                receipt[(old,dest,prior.origin,prior.parcel.label)]+=step.geometry.vol
            ans.append(Trail(prior.origin,prior.original_cell,step.geometry,
                             (*prior.hops,(axis,bi,old,dest))))
            by_target[dest].append(step.geometry)

    validate_nonoverlap(by_target)
    return tuple(ans),dict(receipt)
