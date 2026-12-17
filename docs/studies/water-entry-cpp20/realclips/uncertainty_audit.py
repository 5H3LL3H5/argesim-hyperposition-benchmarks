"""Compare relative background contrast against independent spatial edges."""
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
import subprocess
import sys
root=Path(__file__).parent
manifest=json.loads((root/"cornell-clip-map.v1.json").read_text())
main=next(a for a in manifest["assets"] if a["role"]=="primary")
path=Path(sys.argv[1])/main["name"]
with path.open("rb") as f:
    if hashlib.file_digest(f,"sha256").hexdigest()!=main["sha256"]:raise ValueError("unapproved movie")
notes=[]
excluded=0
for line in (root/"m78-verified.txt").read_text().splitlines():
    if not line.startswith("{"):continue
    k=json.loads(line)
    x=k["dark_envelope_width_px"].values()
    excluded+=sum(a is None for a in x)
    if any(a is not None for a in x):notes.append(k)
ids=[k["idx"] for k in notes]
vf="select="+"+".join(f"eq(n\\,{j})" for j in ids)
raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-filter_threads","1","-vf",vf,
    "-fps_mode","passthrough","-pix_fmt","gray","-f","rawvideo","-"])
differences=[]
for im,r in zip(np.frombuffer(raw,np.uint8).reshape(len(ids),480,720),notes):
    for row,contrast in r["dark_envelope_width_px"].items():
        if contrast is None:continue
        y=int(row)
        s=np.mean(im[y-1:y+2,380:510],axis=0).astype(float)
        g=np.diff(gaussian_filter1d(s,1.1))
        left,_=find_peaks(-g[:65],prominence=5)
        right,_=find_peaks(g[65:],prominence=5);right+=65
        ll=[i for i in left if 35<i<64];rr=[i for i in right if 66<i<96]
        if not(ll and rr):raise RuntimeError("unmatched measurement is not imputable")
        l=min(ll,key=lambda i:g[i]);u=max(rr,key=lambda i:g[i])
        width=int(u-l);a,b=contrast
        differences.append(max(a-width,width-b,0))
        print(f"idx={r['idx']} raw_y={y} contrast_px=[{a},{b}] edge_px={width} "
              f"union_interval_px=[{min(a,width)},{max(b,width)}]")
assert len(differences)==22 and excluded==14 and max(differences)<=5
clock=json.loads((root/"cornell-clip-map.v1.json").read_text())
assert clock["physical_time_status"]=="HOLD"
print(f"M80 PASS: {len(differences)} paired optical widths, {excluded} masked, max method difference "
      f"{max(differences)} px, median {np.median(differences):.1f} px; no camera-time or refraction correction")
