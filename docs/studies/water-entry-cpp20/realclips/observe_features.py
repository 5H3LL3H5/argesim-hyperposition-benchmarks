"""Track projected features where visible; no images or synthetic estimates emitted."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
root=Path(__file__).parent
manifest=json.loads((root/"cornell-clip-map.v1.json").read_text())
masks=json.loads((root/"feature_masks.v1.json").read_text())
asset=next(a for a in manifest["assets"] if a["role"]=="primary")
path=Path(sys.argv[1])/asset["name"]
with path.open("rb") as f:
    if hashlib.file_digest(f,"sha256").hexdigest()!=asset["sha256"]:raise ValueError("unapproved movie")
if masks["clip_revision"]!=manifest["clip_revision"]:raise ValueError("annotation for another source")
lo,hi=manifest["decoded_zero_based_inclusive"]
series=masks["side_frame_annotations"]
if [x["index"] for x in series]!=sorted(set(x["index"] for x in series)):raise ValueError("invalid index order")
inds=list(range(masks["baseline_frames"][0],masks["baseline_frames"][1]+1))+[x["index"] for x in series]
if not all(lo<=i<=hi for i in inds):raise ValueError("annotation outside selected window")
cmd="select="+"+".join(f"eq(n\\,{i})" for i in inds)
raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-filter_threads","1","-vf",cmd,
                             "-fps_mode","passthrough","-pix_fmt","gray","-f","rawvideo","-"])
f=np.frombuffer(raw,np.uint8).reshape(len(inds),480,720).astype(float)
prefix=len(inds)-len(series)
base=np.median(f[:prefix],axis=0)
x0,y0,x1,y1=masks["cavity_signal_roi"]
skipped=0
for ann,z in zip(series,f[prefix:]):
    envelope={}
    for y in masks["depth_sample_rows"]:
        if not y0<=y<y1:raise ValueError("invalid depth-ROI pixel")
        if y in ann["exclude_rows"]:
            envelope[y]=None
            skipped+=1
        else:
            contrast=np.mean(base[y-1:y+2,x0:x1]-z[y-1:y+2,x0:x1],axis=0)
            bounds=[]
            for cutoff in (20.,25.,30.):
                ids=np.flatnonzero(contrast>cutoff)
                if len(ids)<3 or ids[0]==0 or ids[-1]==x1-x0-1:break
                bounds.append(int(ids[-1]-ids[0]+1))
            envelope[y]=[min(bounds),max(bounds)] if len(bounds)==3 else None
    r=ann["rim_band_y"]
    if r is not None and r[0]<masks["upper_pane_boundary_mask_y_lt"]:
        raise ValueError("crown annotation intersects deliberately missing image region")
    print(json.dumps({"idx":ann["index"],"crown":ann["crown"],"rim_raw_y_visible_band":r,
                      "dark_envelope_width_px":envelope},sort_keys=True))
if skipped==0:raise ValueError("negative mask was not exercised")
print("M78: visible ordinal B-II crown and submerged contrast tracked; B-I large cavity not resolved; censored areas remain null")
