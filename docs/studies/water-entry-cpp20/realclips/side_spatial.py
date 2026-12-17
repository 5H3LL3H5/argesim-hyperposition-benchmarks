"""Apparent local in-air spatial scale only, no camera or submerged calibration."""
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
for case,x0 in (("B-I",266),("B-II",445)):
    diam=float(model["profiles"][case]["inputs_SI"]["diameter"])
    values=[]
    for t,b in enumerate(frames):
        b=gaussian_filter(b.astype(float),.8)
        y0=241+(t//2)*.9
        pts=[]
        for theta in np.linspace(-.19,np.pi+.19,96):
            # Lower wall-facing arc is visible. The upper part can be clipped
            # by the editorial pane edge and is deliberately not measured.
            r=np.linspace(12,21,81)
            x=x0+r*np.cos(theta);y=y0+r*np.sin(theta)
            gradient=np.gradient(map_coordinates(b,[y,x],order=1),r)
            j=np.argmax(gradient)
            if gradient[j]>1.8 and 2<j<len(r)-3: pts.append([x[j],y[j]])
        if len(pts)<64:raise RuntimeError("insufficient visible outline")
        x,y=np.array(pts).T
        w=least_squares(lambda p:(np.hypot((x-p[0])/p[2],(y-p[1])/p[3])-1)*17,
             [x0,y0,17,17],loss="soft_l1",f_scale=.55,
             bounds=([x0-4,y0-4,13,13],[x0+4,y0+4,21,21]))
        rms=float(np.sqrt(np.mean(w.fun**2)))
        if not w.success or rms>.4:raise RuntimeError("unreliable silhouette fit")
        values.append([2*w.x[2],2*w.x[3],rms])
    z=np.array(values)
    bounds=diam*1000/z[:,:2]
    print(f"{case} raw apparent diameter px H/V median={np.median(z[:,:2],axis=0).round(4).tolist()}, "
          f"arc_fit_max_px={max(z[:,2]):.4f}")
    print(f"{case} raw mm/px H/V observed_range_min={bounds.min(axis=0).round(5).tolist()} "
          f"max={bounds.max(axis=0).round(5).tolist()}; horizontal display scale=raw*9/8")
print("M74 local side scale checked before contact only; camera depth, crop geometry and refraction unqualified")
