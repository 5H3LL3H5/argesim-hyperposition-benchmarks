"""Offline donor-volume bounds from a PRE-state and signed MAC flux dump."""
import argparse
import csv
import json
import math
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product


@dataclass(frozen=True)
class Sample:
    alpha: F
    c: tuple


def read_grid(filename, n):
    if not 3 <= n <= 64:
        raise ValueError("outside audited grid bounds")
    ans={}
    with open(filename, encoding="utf-8", newline="") as src:
        for i,row in enumerate(csv.DictReader(src)):
            if i>=n**3:
                raise ValueError("oversized grid dump")
            pt=tuple(int(row[d]) for d in ("x","y","z"))
            if (int(row["id"])!=i or pt!=(i%n,i//n%n,i//(n*n))):
                raise ValueError("not a complete ordered Cartesian dump")
            def binary(value):
                q=float(value)
                if not math.isfinite(q):
                    raise ValueError("nonfinite data")
                return F.from_float(q)
            a=binary(row["alpha"])
            q=tuple(binary(row[d]) for d in ("positive_x","positive_y","positive_z"))
            if not 0<=a<=1 or any(abs(x)>1 for x in q):
                raise ValueError("values outside transport bounds")
            ans[pt]=Sample(a,q)
    if len(ans)!=n**3:
        raise ValueError("incomplete grid dump")
    return ans


def phase_extent(a, q):
    """Intersection of a volume-a liquid subset and volume-q stream tube."""
    if not (0<=a<=1 and 0<=q<=1):
        raise ValueError("invalid subset volume")
    return max(0,a+q-1), min(a,q)


def neighbor(pt,n,d,s):
    return tuple((x+(s if k==d else 0))%n for k,x in enumerate(pt))


def audit(data,n,center):
    local=data[center]
    rows=[]
    for d,s in product(range(3),(-1,1)):
        pt=neighbor(center,n,d,s)
        a=data[pt].alpha
        out=local.c[d] if s==1 else -data[pt].c[d]
        lo,hi=phase_extent(local.alpha if out>=0 else a,abs(out))
        rows.append((("+" if s>0 else "-")+"xyz"[d],pt,a,out,lo,hi))
    outgoing=[r for r in rows if r[3]>0]
    incoming=[r for r in rows if r[3]<0]
    # The mutually disjoint stream-tube assumption is explicit here. These
    # are outer volume bounds, not reconstructed water transfers.
    total=sum(r[3] for r in outgoing)
    out_lo,out_hi=phase_extent(local.alpha,total)
    in_lo=sum(r[4] for r in incoming)
    in_hi=sum(r[5] for r in incoming)
    a_lo,a_hi=local.alpha-out_hi+in_lo,local.alpha-out_lo+in_hi
    return rows,(a_lo,a_hi),total+sum(r[3] for r in incoming)


def exclusive_witness(a, exits):
    """For orthogonal outgoing face slabs, put all liquid in one slab only
    or in no slab. Construct rectangular-box volume witnesses, not a model.
    """
    retained=math.prod(1-q if q else 1 for q in exits)
    if not (0<a<1 and all(0<=q<1 for q in exits) and a<=retained):
        raise ValueError("fixture cannot construct a retained witness")
    capacities=tuple(q*math.prod(1-r for j,r in enumerate(exits) if d!=j)
                     for d,q in enumerate(exits))
    if any(0<cap<a for cap in capacities):
        raise ValueError("fixture cannot construct an exclusive witness")
    return retained,capacities


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("pre_state")
    parser.add_argument("n",type=int)
    parser.add_argument("cell",type=int,nargs=3)
    args=parser.parse_args()
    pt=tuple(args.cell)
    data=read_grid(args.pre_state,args.n)
    rows,b,gcl=audit(data,args.n,pt)
    # This additional witness applies only when at most one side per axis exits.
    if any(rows[i][3]>0 and rows[i+1][3]>0 for i in range(0,6,2)):
        raise ValueError("two exits on one axis outside witness")
    caps=exclusive_witness(data[pt].alpha,[max(rows[i][3],rows[i+1][3],0)
                                            for i in range(0,6,2)])
    print(json.dumps({
        "cell":pt,"alpha":float(data[pt].alpha),
        "faces":[[face,xyz,*map(float,(a,q,lo,hi))] for face,xyz,a,q,lo,hi in rows],
        "alpha_outer_bounds_disjoint":list(map(float,b)),
        "signed_gcl_defect":float(gcl),
        "retained_box_capacity":float(caps[0]),
        "exclusive_exit_box_capacities":list(map(float,caps[1])),
    }, indent=2))


if __name__=="__main__":
    main()
