"""Apparent top-view local in-air scale; separate contour fit ambiguity from perspective."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from scipy.optimize import least_squares
root=Path(__file__).parent
manifest=json.loads((root/"cornell-clip-map.v1.json").read_text())
asset=next(a for a in manifest["assets"] if a["role"]=="primary")
path=Path(sys.argv[1])/asset["name"]
with path.open("rb") as f:
    if hashlib.file_digest(f,"sha256").hexdigest()!=asset["sha256"]:raise ValueError("wrong source")
metadata=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
    "stream=width,height,sample_aspect_ratio","-of","json",str(path)]))["streams"][0]
if (metadata["width"],metadata["height"],metadata["sample_aspect_ratio"])!=(720,480,"8:9"):
    raise ValueError("unexpected raster geometry")
model=json.loads((root.parent/"fallmatrix/B-I_B-II-SI.v1.json").read_text())
first,last=1048,1054
raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-vf",f"select=between(n\\,{first}\\,{last})",
    "-fps_mode","passthrough","-pix_fmt","gray","-f","rawvideo","-"])
frames=np.frombuffer(raw,np.uint8).reshape(last-first+1,480,720)
for case,x0 in (("B-I",269),("B-II",449)):
    diam=float(model["profiles"][case]["inputs_SI"]["diameter"])
    values=[]
    for t,b in enumerate(frames):
        b=gaussian_filter(b.astype(float),.8)
        y0=111.
        for mode,angles in (("full",np.linspace(-np.pi,np.pi,128,endpoint=False)),
                            ("bright_arc_only",np.linspace(.52,2.67,96))):
            pts=[]
            for theta in angles:
                r=np.linspace(40,56,100)
                x=x0+r*np.cos(theta);y=y0+r*np.sin(theta)
                v=np.gradient(map_coordinates(b,[y,x],order=1),r)
                d=np.abs(v) if mode=="full" else -v
                j=np.argmax(d)
                if d[j]>1.8 and 2<j<len(r)-3:pts.append([x[j],y[j]])
            if len(pts)<64:raise RuntimeError("insufficient visible outline")
            x,y=np.array(pts).T
            w=least_squares(lambda p:(np.hypot((x-p[0])/p[2],(y-p[1])/p[3])-1)*48,
                [x0,y0,48,48],loss="soft_l1",f_scale=.55,
                bounds=([x0-7,y0-12,42,37],[x0+7,y0+12,55,61]))
            rms=float(np.sqrt(np.mean(w.fun**2)))
            if not w.success:raise RuntimeError("silhouette optimization failed")
            if mode=="full":
                if rms>2.:raise RuntimeError("top contour failed full-fit cradle")
                values.append([2*w.x[2],2*w.x[3],rms,0.])
            elif case=="B-I":
                values[-1][3]=w.x[1]
    z=np.array(values)
    bounds=diam*1000/z[:,:2]
    print(f"{case} full apparent raw H/V px median={np.median(z[:,:2],axis=0).round(4).tolist()}, "
          f"arc_fit_max_px={max(z[:,2]):.4f}")
    print(f"{case} raw mm/px H/V observed_range_min={bounds.min(axis=0).round(5).tolist()} "
          f"max={bounds.max(axis=0).round(5).tolist()}")
    if case=="B-I":
        count=int(np.sum(z[:,3]<99.01))
        if count<5:raise RuntimeError("poorly constrained partial-arc negative control missing")
        print(f"B-I bright-arc-only vertical centre hits its imposed bound on {count} of 7 frames")
print("M75 apparent top-view scale only; geometric, perspective and lens calibration not identified")
