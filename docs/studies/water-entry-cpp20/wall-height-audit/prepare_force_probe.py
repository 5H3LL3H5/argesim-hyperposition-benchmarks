"""Export only the 111 previously uncovered faces; verified local inputs."""
import csv
import hashlib
import io
from pathlib import Path
import struct
import sys
import math
from wall_rest_audit import candidates
from width_audit import scan


def main(cp,fc):
    n=64
    raw=Path(cp).read_bytes()
    table=Path(fc).read_bytes()
    if (hashlib.sha256(raw).hexdigest()!="1060cd9854d2cb92a8407a9248ab2ea4648c3d4da490a9caf460ae7f62b543cd"
        or hashlib.sha256(table).hexdigest()!="145118a7b3e906f634bbdaa1cbfd3f7808103830847291a8a1487da05b77aeec"):
        raise ValueError("unexpected evidence snapshot")
    a=struct.unpack(f"<{n**3}d",raw)
    counts=[0,0]
    for row in csv.reader(io.StringIO(table.decode("utf-8"),newline="")):
        if row[0]!="hole":
            continue
        uv=[tuple(map(int,row[i:i+3])) for i in (1,4)]
        ids=[(z*n+y)*n+x for x,y,z in uv]
        da=abs(a[ids[0]]-a[ids[1]])
        if not math.isclose(da,float(row[-1]),rel_tol=1e-10):
            raise ValueError("face jump disagreeing with checkpoint")
        strong=da>1e-8
        k=0.
        if strong:
            matches=[m[-1] for p in uv for m in scan(a,n,p,1e-18)]
            if not matches:
                matches=[m[-1] for p in uv for m in candidates(a,n,p,1e-18,True)]
            if not matches:
                raise ValueError("missing locally measured strong curvature")
            k=.5*(min(matches)+max(matches))
        counts[strong]+=1
        print(*ids,int(strong),format(k,'.17g'))
    if counts!=[58,53]:
        raise ValueError("unexpected support counts")

if __name__=="__main__":
    main(*sys.argv[1:])
