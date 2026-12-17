"""Ordinal first-contact brackets; visual lower bound plus independent below-line onset."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
root=Path(__file__).parent
manifest=json.loads((root/"cornell-clip-map.v1.json").read_text())
path=Path(sys.argv[1])
origin=1048
visual={"B-I":(1054,1060),"B-II":(1054,1060)}
found={k:[] for k in visual}
for asset in manifest["assets"]:
    fn=path/asset["name"]
    with fn.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    if digest!=asset["sha256"]:raise ValueError("unapproved media source")
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(fn),"-filter_threads","1","-vf",
         f"select=between(n\\,{origin}\\,1072),scale=720:480:flags=area","-fps_mode","passthrough",
         "-pix_fmt","gray","-f","rawvideo","-"])
    images=np.frombuffer(raw,np.uint8).reshape(25,480,720).astype(float)
    for case,x in (("B-I",266),("B-II",445)):
        for y in (265,266,267):
            region=images[:,y:y+4,x-7:x+8]
            background=np.median(region[:6],axis=0)
            s=(background-region).mean(axis=(1,2))
            for threshold in (10.,15.,20.):
                ids=np.flatnonzero((s[:-1]>threshold)&(s[1:]>threshold))
                if not len(ids):raise RuntimeError("no sustained sub-line observation")
                found[case].append(origin+int(ids[0]))
for case,pieces in found.items():
    first,last=min(pieces),max(pieces)
    lo,hi=visual[case]
    if not(lo<first<=hi<=last<=hi+2):raise RuntimeError("methods or source versions disagree beyond tolerance")
    print(f"{case}: visual ordinal interval [{lo},{hi}]; algorithmic first sub-line signal range [{first},{last}]; "
          f"endpoint disagreement {0 if lo<=first<=hi else first-hi} to {last-hi} exported pictures")
print("M77 checked: both cases and source versions, no physical timestamp or sub-frame contact estimate")
