"""Independent per-pane transition audit; no frame bytes written to disk."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
p=Path(__file__).parent
manifest=json.loads((p/"cornell-clip-map.v1.json").read_text())
audit=json.loads((p.parent/"cpp-aufprallkern/media-audit/audit-playback.json").read_text())
W,H=audit["thumbnail_width_height"]
lo,hi=manifest["decoded_zero_based_inclusive"]
pre,post=lo-72,hi+168
media=Path(sys.argv[1])
sets={}
def scores(x):
    delta=np.abs(np.diff(x.astype(np.int16),axis=0)).mean(axis=(1,2))
    loc=np.array([np.median(np.delete(delta[max(0,i-2):i+3],min(i,2))) for i in range(len(delta))])
    return np.divide(delta,loc,out=np.full_like(delta,np.inf),where=loc>0),delta
for item in manifest["assets"]:
    fn=media/item["name"]
    with fn.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    if digest!=item["sha256"]:raise ValueError("unapproved bitstream version")
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(fn),"-filter_threads","1","-vf",
         f"select=between(n\\,{pre}\\,{post}),scale={W}:{H}:flags=area","-fps_mode","passthrough",
         "-pix_fmt","gray","-f","rawvideo","-"])
    v=np.frombuffer(raw,dtype=np.uint8).reshape(post-pre+1,H,W)
    cut_votes=[]
    for name,panel in audit["panels"].items():
        x0,y0,x1,y1=panel["roi_pixels_xyxy"]
        crop=v[:,y0:y1,x0:x1]
        cut_ratios,cut_levels=scores(crop)
        cut_votes.append((cut_ratios>4.)&(cut_levels>15.))
        for shrink in (0,3):
            use=crop[lo-pre:hi-pre+1]
            if shrink: use=use[:,shrink:-shrink,shrink:-shrink]
            r,_=scores(use)
            idx=np.flatnonzero(r<.4)+lo+1
            near=int(np.count_nonzero(np.isin(np.diff(idx),[4,5])))
            sets[(item["role"],name,shrink)]=set(map(int,idx))
            print(f"{item['role']} {name} crop_inset={shrink} short={len(idx)} gaps_4_or_5={near}")
    cuts=np.flatnonzero(np.sum(cut_votes,axis=0)>=3)+pre+1
    within=[int(i) for i in cuts if lo<i<=hi]
    print(f"{item['role']} major-cut candidates surrounding window: {list(map(int,cuts))}, inside {within}")
    if within:raise RuntimeError("clip needs a separate analysis across scene boundaries")
for pane in audit["panels"]:
    common=set.intersection(*(seq for (_,name,_),seq in sets.items() if name==pane))
    gaps=np.diff(sorted(common))
    n=int(np.count_nonzero(np.isin(gaps,[4,5])))
    if ("side" in pane and (len(common)<26 or n<20)) or ("top" in pane and len(common)>2):
        raise RuntimeError("cross-export/crop transition contrast not reproduced")
    print(f"{pane}: cross-export/crop short agreement={len(common)}, spacings_4_or_5={n}")
print("M76 PASS: per-pane timing-cadence audit; thresholds label frame changes, not repeated original frames; camera time HOLD")
