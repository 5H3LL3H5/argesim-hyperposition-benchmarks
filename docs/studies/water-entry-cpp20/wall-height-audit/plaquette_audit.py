"""Exact loop residual for a prescribed frozen-face perturbation."""
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import hashlib
import json
import math
import struct
import sys


def circulation_bound(oriented,dt_over_h):
    """Oriented pressure jump intervals and positive face mobilities."""
    denominator=F(0)
    lo=hi=F(0)
    for interval,beta in oriented:
        beta=F(beta)
        if beta<=0:
            raise ValueError("nonpositive mobility")
        if interval is None:
            return None
        a,b=interval
        if a>b:
            raise ValueError("inverted uncertainty interval")
        lo+=a
        hi+=b
        denominator+=1/beta
    if denominator==0 or dt_over_h<=0:
        raise ValueError("empty loop or invalid step")
    c=max(lo,-hi,0)
    return (lo,hi), (c*dt_over_h)**2/denominator


def plaquettes(n,edges):
    """All elementary coordinate-plane loops touching listed positive edges."""
    def plus(p,d,s=1):
        return tuple(v+s*(i==d) for i,v in enumerate(p))
    found=set()
    for l,r in edges:
        p=(l%n,l//n%n,l//(n*n))
        q=(r%n,r//n%n,r//(n*n))
        if not (0<=l<r<n**3 and sum(abs(x-y) for x,y in zip(p,q))==1):
            raise ValueError("invalid oriented edge")
        axis=next(i for i in range(3) if p[i]!=q[i])
        for d in range(3):
            if d==axis:continue
            for s in (-1,1):
                o=p if s>0 else plus(p,d,-1)
                if 0<=o[d]<n-1:
                    found.add((o,*sorted((axis,d))))
    for p,d,e in sorted(found):
        xyz=(p,plus(p,d),plus(plus(p,d),e),plus(p,e))
        ids=tuple((z*n+y)*n+x for x,y,z in xyz)
        yield (p,d,e),tuple(zip(ids,ids[1:]+ids[:1]))


def report(a,n,k,which):
    # All unselected edges in this matched comparison have prescribed
    # delta-kappa zero. This does not describe the unknown physical force.
    edges={key for key,tag in k.items() if tag[0]==which}
    strongest=None;num=nonzero=0
    for where,loop in plaquettes(n,edges):
        data=[]
        for x,y in loop:
            v=k.get(tuple(sorted((x,y))),(None,F(8)))
            dx=v[1]-8 if v[0]==which else 0
            al,ar=map(F,(a[x],a[y]))
            q=F("0.0728")*dx*(ar-al)
            b=1/(F("1.204")+F("996.996")*(al+ar)/2)
            data.append(((q,q),b))
        (c,_),energy=circulation_bound(data,F("0.128"))
        num+=1
        if c:nonzero+=1
        if strongest is None or energy>strongest[0]:
            strongest=(energy,where,c)
    if strongest is None:
        raise ValueError("no loop from selected faces")
    return dict(loops=num,nonzero=nonzero,strongest=strongest[1],
                circulation_pa=float(strongest[2]),weighted_l2_min=math.sqrt(strongest[0]))


def main(cp,face_table):
    raw=Path(cp).read_bytes()
    if hashlib.sha256(raw).hexdigest()!="1060cd9854d2cb92a8407a9248ab2ea4648c3d4da490a9caf460ae7f62b543cd":
        raise ValueError("unexpected evidence snapshot")
    n=64;a=struct.unpack(f"<{n**3}d",raw);m={}
    for row in Path(face_table).read_text().splitlines():
        l,r,tag,k=row.split()
        key=int(l),int(r)
        if key in m or tag not in ("0","1"):
            raise ValueError("invalid selected face")
        m[key]=(int(tag),F(k) if int(tag) else F(16))
    if (len(m),sum(tag for tag,_ in m.values()))!=(111,53):
        raise ValueError("unexpected selected face inventory")
    for which in (1,0):
        print(json.dumps(report(a,n,m,which),sort_keys=True))

if __name__=="__main__":
    main(*sys.argv[1:])
