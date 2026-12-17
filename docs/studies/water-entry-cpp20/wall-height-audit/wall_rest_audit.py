"""Read-only local wall chart on the previously uncovered strong faces."""
import csv
import hashlib
import io
import json
import math
import struct
import sys
from pathlib import Path
from width_audit import scan, closure


def wall_k(first,second,h,cos_theta=-.5):
    n=len(first)
    if n not in (3,5) or len(second)!=n or h<=0 or abs(cos_theta)>=1:
        raise ValueError("invalid wall rows")
    if n==3:
        def extend(r):
            a,b,c=r
            return [3*a-3*b+c,a,b,c,3*c-3*b+a]
        first,second=extend(first),extend(second)
    wall=[1.5*a-.5*b for a,b in zip(first,second)]
    factor=-cos_theta/math.sqrt(1-cos_theta*cos_theta)
    ghost=[first[i]-h*factor*math.hypot(1,(wall[i+1]-wall[i-1])/(2*h))
           for i in (1,2,3)]
    y=(first[3]-first[1])/(2*h)
    z=(second[2]-ghost[1])/(2*h)
    yy=(first[3]-2*first[2]+first[1])/h**2
    zz=(second[2]-2*first[2]+ghost[1])/h**2
    yz=(second[3]-second[1]-ghost[2]+ghost[0])/(4*h*h)
    t=1+y*y+z*z
    return -((1+z*z)*yy-2*y*z*yz+(1+y*y)*zz)/(t*math.sqrt(t))


def candidates(a,n,p,err,require_outer):
    if p[2]!=0:
        return []
    def line(d,s,i,z,l,r):
        q=list(p);q[1-d]+=i;q[2]=z
        vals=[]
        for t in range(-l,r+1):
            v=list(q);v[d]+=s*t
            if not all(0<=x<n for x in v):
                return None
            vals.append(a[(v[2]*n+v[1])*n+v[0]])
        return vals
    def admissible(v):
        return (v is not None and closure(v)<=err and not
                any(x==y and err<x<1-err for x,y in zip(v,v[1:])))
    result=[]
    for d in (0,1):
        for s in (-1,1):
            for l in range(1,7):
                for r in range(1,7):
                    c=line(d,s,0,0,l,r)
                    if c is None or max(c[l-1]-c[l],c[l]-c[l+1])<=err:
                        continue
                    rows=[]
                    for z in (0,1):
                        stencil=[line(d,s,i,z,l,r) for i in (-2,-1,0,1,2)]
                        middle=stencil[1:4]
                        if not all(map(admissible,middle)):
                            break
                        # Any real outer column showing a reversed interface
                        # invalidates the shorter chart, even when it is not fit.
                        if any(v is not None and any(y-x>err for x,y in zip(v,v[1:]))
                               for v in (stencil[0],stencil[4])):
                            break
                        if require_outer and not all(map(admissible,stencil)):
                            break
                        rows.append([(math.fsum(v)-l-.5)/n for v in
                                     (stencil if require_outer else middle)])
                    if len(rows)==2:
                        result.append((d,s,l,r,wall_k(*rows,1./n)))
    return result


def main(cp,fc):
    n=64
    raw=Path(cp).read_bytes();table=Path(fc).read_bytes()
    if (hashlib.sha256(raw).hexdigest()!="1060cd9854d2cb92a8407a9248ab2ea4648c3d4da490a9caf460ae7f62b543cd"
        or hashlib.sha256(table).hexdigest()!="145118a7b3e906f634bbdaa1cbfd3f7808103830847291a8a1487da05b77aeec"):
        raise ValueError("unexpected evidence snapshot")
    a=struct.unpack(f"<{n**3}d",raw);err=1e-18
    holes=[]
    for row in csv.reader(io.StringIO(table.decode("utf-8"),newline="")):
        if row[0]!="hole" or float(row[-1])<=1e-8:
            continue
        uv=[tuple(map(int,row[i:i+3])) for i in (1,4)]
        if any(scan(a,n,p,err) for p in uv):
            continue
        ks=[[],[]]
        for j,wide in enumerate((True,False)):
            for p in uv:
                ks[j]+=candidates(a,n,p,err,wide)
        holes.append(dict(cells=uv,alpha_jump=float(row[-1]),five=len(ks[0]),three=len(ks[1]),
                          k_ranges=[[min(k[-1] for k in z),max(k[-1] for k in z)] if z else None for z in ks]))
    if len(holes)!=10:
        raise ValueError("changed interior inventory")
    for row in holes: print(json.dumps(row,sort_keys=True))


if __name__=="__main__":
    main(*sys.argv[1:])
