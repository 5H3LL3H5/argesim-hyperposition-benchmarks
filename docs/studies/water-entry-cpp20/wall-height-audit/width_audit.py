"""Read-only width/axis sensitivity on saved interior, non-wall HF stencils."""
import argparse
import io
import csv
import hashlib
import json
import math
from pathlib import Path
import struct
from collections import Counter


def curvature(H,h):
    y=(H[5]-H[3])/(2*h)
    z=(H[7]-H[1])/(2*h)
    yy=(H[5]-2*H[4]+H[3])/(h*h)
    zz=(H[7]-2*H[4]+H[1])/(h*h)
    yz=(H[8]-H[6]-H[2]+H[0])/(4*h*h)
    t=1+y*y+z*z
    return -((1+z*z)*yy-2*y*z*yz+(1+y*y)*zz)/(t*math.sqrt(t))


def closure(vals):
    # Residual only; do not authorize a fit or clip the input field.
    return max(1-vals[0],vals[-1],*(r-l for l,r in zip(vals,vals[1:])))


def scan(a,n,p,limit):
    if p[2]==0:
        return []
    def line(origin,d,s):
        out={}
        for u in range(-6,7):
            q=list(origin);q[d]+=s*u
            if all(0<=x<n for x in q):
                out[u]=a[(q[2]*n+q[1])*n+q[0]]
        return out
    result=[]
    for d in range(3):
        b=1 if d==0 else 0
        c=1 if d==2 else 2
        for sign in (-1,1):
            lines=[]
            for j in (-1,0,1):
                for i in (-1,0,1):
                    q=list(p);q[b]+=i;q[c]+=j
                    lines.append(line(q,d,sign))
            for l in range(1,7):
                for r in range(1,7):
                    H=[];worst=0.
                    for k,L in enumerate(lines):
                        if -l not in L or r not in L:
                            break
                        v=[L[t] for t in range(-l,r+1)]
                        err=closure(v)
                        if (err>limit or
                            any(x==y and limit<x<1-limit for x,y in zip(v,v[1:])) or
                            (k==4 and not max(L[-1]-L[0],L[0]-L[1])>limit)):
                            break
                        H.append((math.fsum(v)-l-.5)/n)
                        worst=max(worst,err)
                    if len(H)==9:
                        result.append((d,sign,l,r,worst,curvature(H,1./n)))
    return result


def report(a,n,pt_pairs,limit):
    hist=Counter();spans=[];across=[];same=[]
    for u,v in pt_pairs:
        fits=[scan(a,n,p,limit) for p in (u,v)]
        both=fits[0]+fits[1]
        hist[len(both)>0]+=1
        if not both:
            continue
        all_k=[x[-1] for x in both]
        spread=max(all_k)-min(all_k)
        spans.append((spread,u,v,len(both),[min(all_k),max(all_k)]))
        for rows in fits:
            groups={}
            for d,s,l,r,err,k in rows:
                groups.setdefault((d,s),[]).append(k)
            if len(groups)>1:
                ks=[k for vs in groups.values() for k in vs]
                across.append(max(ks)-min(ks))
            for ks in groups.values():
                if len(ks)>1:
                    same.append(max(ks)-min(ks))
    return dict(limit=limit,covered=hist[True],total=len(pt_pairs),
                worst_face_spans=sorted(spans,reverse=True)[:3],
                multi_axis_anchors=len(across),max_axis_width_spread=max(across,default=None),
                multi_width_axis_anchors=len(same),max_fixed_axis_width_spread=max(same,default=None))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("checkpoint",type=Path)
    parser.add_argument("face_csv",type=Path)
    args=parser.parse_args()
    n=64
    raw=args.checkpoint.read_bytes()
    if hashlib.sha256(raw).hexdigest()!="1060cd9854d2cb92a8407a9248ab2ea4648c3d4da490a9caf460ae7f62b543cd":
        raise ValueError("unexpected checkpoint")
    a=struct.unpack(f"<{n**3}d",raw)
    if any(not 0<=f<=1 for f in a):
        raise ValueError("invalid input alpha")
    csv_raw=args.face_csv.read_bytes()
    if hashlib.sha256(csv_raw).hexdigest()!="145118a7b3e906f634bbdaa1cbfd3f7808103830847291a8a1487da05b77aeec":
        raise ValueError("unexpected face inventory")
    rows=list(csv.reader(io.StringIO(csv_raw.decode("utf-8"),newline="")))
    pt_pairs=[]
    for row in rows:
        if row[0]!="hole":
            continue
        u,v=(tuple(int(x) for x in row[i:i+3]) for i in (1,4))
        if (len(row)!=10 or any(not 0<=x<n for x in u+v) or
                sum(abs(x-y) for x,y in zip(u,v))!=1):
            raise ValueError("not a valid face")
        if float(row[-1])>1e-8:
            pt_pairs.append((u,v))
    if len(pt_pairs)!=53:
        raise ValueError("unexpected strong-face inventory")
    for e in (0.,1e-18,1e-15,1e-12):
        print(json.dumps(report(a,n,pt_pairs,e),sort_keys=True))


if __name__=="__main__":
    main()
