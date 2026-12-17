"""A deep-neck contrast check cannot supply evidence of surface closure."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
root=Path(__file__).parent
manifest=json.loads((root/"cornell-clip-map.v1.json").read_text())
lo,hi=manifest["decoded_zero_based_inclusive"]
pre=list(range(1048,1054))
deep_check=[1174,1175,1176]
if max(deep_check)>hi or min(pre)<lo:raise ValueError("outside qualified editorial selection")
def classify(deep_break, upper_orifice_observable, upper_break):
    return {"projected_deep_break":deep_break,
            "surface_closure":upper_break if upper_orifice_observable else "unobservable"}
assert classify(True,False,True)["surface_closure"]=="unobservable"
assert classify(False,True,True)["projected_deep_break"] is False
assert classify(True,True,False)["surface_closure"] is False
for a in manifest["assets"]:
    fn=Path(sys.argv[1])/a["name"]
    with fn.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=a["sha256"]:raise ValueError("wrong source")
    filt="select="+"+".join(f"eq(n\\,{j})" for j in pre+deep_check)+",scale=720:480:flags=area"
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(fn),"-filter_threads","1","-vf",filt,
         "-fps_mode","passthrough","-pix_fmt","gray","-f","rawvideo","-"])
    images=np.frombuffer(raw,np.uint8).reshape(len(pre)+len(deep_check),480,720).astype(float)
    steady=np.median(images[:len(pre),319:322,430:464],axis=0)
    # This strip lies below the surface and between the projected lobes.
    neck=(steady-images[len(pre):,319:322,430:464]).mean(axis=1)
    signatures={}
    for cutoff in (20,25,30):
        counts=np.count_nonzero(neck>cutoff,axis=1)
        signatures[cutoff]=counts.tolist()
    robust=all(c[0]>=4 and c[1]>=4 and 3*c[2]<=min(c[0],c[1]) for c in signatures.values())
    print(f"{a['role']} deeply located strip contrast signatures 1174/1175/1176: {signatures}")
    if not robust:raise RuntimeError("neck contrast drop is not robust across thresholds")
print("B-II: visible deep discontinuity bracket [1175,1176]; surface sealing unobservable, not inferred")
print("B-I: no resolved large-neck signature for annotation; no certified absence of microscopic events")
print("M79 PASS ordinal annotation; surface/deep substitution rejected")
