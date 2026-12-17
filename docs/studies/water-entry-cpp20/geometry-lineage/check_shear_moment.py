"""Cross-check disjoint-box lineage receipts against independent moment bounds."""
from collections import defaultdict
from fractions import Fraction as F
from exact_lineage import occupied_cell
from exact_shear import shear
from moment_bound import enclosure


def verify(trails, axis, control, bands, dims):
    if any(b.high>b.low+1 or b.high>(b.low//1)+1 for b in bands):
        raise ValueError("use separately bounded cell-local strips")
    out, receipts=shear(trails,axis,control,bands,dims)
    # Aggregate accepted PRE geometry directly. A strip is normalized to
    # unit transverse area; the longitudinal coordinate is unscaled.
    expected=defaultdict(lambda:[F(0),F(0),F(0)])
    for p in trails:
        cell=occupied_cell(p.parcel)
        l,r=p.parcel.lo,p.parcel.hi
        for bi,b in enumerate(bands):
            height=min(r[control],b.high)-max(l[control],b.low)
            if height<=0 or b.shift==0:
                continue
            j=3-axis-control
            scale=F(height*(r[j]-l[j]),b.high-b.low)
            x=r[axis]-cell[axis]
            y=l[axis]-cell[axis]
            if b.shift>0:
                x,y=1-y,1-x
            e=expected[cell,bi,p.parcel.label]
            e[0]+=scale*(x-y)
            e[1]+=scale*(x*x-y*y)/2
            q=abs(b.shift)
            e[2]+=scale*max(0,min(q,x)-y)
    cross=defaultdict(F)
    for p in out:
        _,bi,src,dst=p.hops[-1]
        if src!=dst:
            cross[src,bi,p.parcel.label]+=p.parcel.vol
    for (cell,bi,phase),(alpha,m,exact) in expected.items():
        b=bands[bi]
        got=F(cross.pop((cell,bi,phase),0))/(b.high-b.low)
        lo,hi=enclosure(alpha,abs(b.shift),(m,m),bits=32)
        if got!=exact or not lo<=got<=hi:
            raise ValueError("phase receipt fails independent geometry or moment accounting")
    if any(cross.values()):
        raise ValueError("unexpected exported phase or strip")
    # Verify origin keys in the shared receipts reproduce crossings.
    aggregate=defaultdict(F)
    for p in out:
        _,_,src,dst=p.hops[-1]
        if src!=dst:
            aggregate[src,dst,p.origin,p.parcel.label]+=p.parcel.vol
    if receipts!=aggregate:
        raise ValueError("aggregate receipt changed origin or shared direction")
    return out,receipts,len(expected)
