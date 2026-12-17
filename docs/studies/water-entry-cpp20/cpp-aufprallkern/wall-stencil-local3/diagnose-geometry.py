import csv
import hashlib
import pathlib
import struct
from collections import Counter

root=pathlib.Path('.')
raw=(root/'cap120-pre-step7.bin').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='1060cd9854d2cb92a8407a9248ab2ea4648c3d4da490a9caf460ae7f62b543cd'
n=64
a=struct.unpack(f'<{n**3}d',raw)
rows=[r for r in csv.reader((root/'full-sharp-checkpoint.csv').open()) if r[0]=='hole']
assert len(rows)==111
strong=[r for r in rows if float(r[-1])>1e-8]

def cell(p):
    x,y,z=p
    return a[(z*n+y)*n+x]

def line(p,d,s,lo,hi):
    vals=[]
    for u in range(-lo,hi+1):
        q=list(p);q[d]+=s*u
        if not all(0<=c<n for c in q):return None
        vals.append(cell(q))
    return vals

def failures(values,tol):
    if values is None:return {'grid'}
    tags=set()
    if (1-values[0])>tol or values[-1]>tol:tags.add('endpoints')
    if max((y-x for x,y in zip(values,values[1:])),default=0)>tol:tags.add('reverse')
    if any(x==y and tol<x<1-tol for x,y in zip(values,values[1:])):tags.add('plateau')
    return tags

def qualifies(p,tol):
    stats=Counter()
    for d in range(3 if p[2] else 2):
        b=1 if d==0 else 0
        c=1 if d==2 else 2
        for sign in (-1,1):
            for lo in range(1,7):
                for hi in range(1,7):
                    clear=True
                    for j in (0,1) if p[2]==0 else (-1,0,1):
                        for i in (-1,0,1):
                            v=list(p);v[b]+=i;v[c]+=j
                            vals=line(v,d,sign,lo,hi)
                            tags=failures(vals,tol)
                            if i==0 and j==0 and vals is not None:
                                if not any(vals[u+lo-1]-vals[u+lo]>tol for u in (0,1)):tags.add('anchor')
                            if tags:
                                stats.update(tags);clear=False
                    if clear: return True,stats
    return False,stats

for tol in (0,1e-18,1e-15,1e-12,1e-9,1e-6):
    covered=0;why=Counter()
    for row in strong:
        ok=False
        for s in (1,4):
            p=tuple(map(int,row[s:s+3]))
            q,w=qualifies(p,tol)
            ok |= q
            if not q:why.update(w)
        covered+=ok
    print('tol',tol,'face_count',len(strong),'with_a_local_candidate',covered,'failures',dict(why))

maxrow=max(strong,key=lambda r:float(r[-1]))
print('max_jump_face',maxrow)
for s in (1,4):
    p=tuple(map(int,maxrow[s:s+3]))
    for d in range(3):
        v=line(p,d,1,6,6)
        print('anchor',p,'axis',d,'column',v)
