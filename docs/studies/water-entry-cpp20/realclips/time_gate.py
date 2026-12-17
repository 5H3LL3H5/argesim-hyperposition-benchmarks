"""Fail closed unless a transcribed physical timing map is explicitly qualified."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import math
@dataclass(frozen=True)
class Decision:
    ordinal_events: bool
    elapsed_playback_report: bool
    absolute_physical: bool
    reason: str

def verdict(clip, calibration_bytes=None, qualified_sha256=()):
    if clip.get("timing_class")!="decoded_playback_index_only":
        return Decision(False,False,False,"invalid clip timeline")
    if calibration_bytes is None:
        return Decision(True,True,False,"no independently qualified physical frame map")
    digest=hashlib.sha256(calibration_bytes).hexdigest()
    if digest not in qualified_sha256:
        return Decision(True,True,False,"calibration digest is not in the independently qualified list")
    try:
        c=json.loads(calibration_bytes)
        if c.get("basis") not in {"original_camera_timestamps","original_trigger_index_with_time_table"}:
            raise ValueError("not a physical acquisition map")
        if c.get("clip_revision")!=clip.get("clip_revision"):
            raise ValueError("wrong editorial clip")
        if c.get("media_sha256")!={a["role"]:a["sha256"] for a in clip["assets"]}:
            raise ValueError("wrong source versions")
        lo,hi=clip["decoded_zero_based_inclusive"]
        for view in ("side","top"):
            samples=c["views"][view]
            if [r[0] for r in samples]!=list(range(lo,hi+1)):
                raise ValueError("frame map does not cover selected frames")
            t=[r[1] for r in samples]
            if not all(isinstance(s,(int,float)) and math.isfinite(s) for s in t):
                raise ValueError("nonfinite camera time")
            if not all(x<y for x,y in zip(t,t[1:])):
                raise ValueError("repeated or nonmonotone camera acquisition")
            if any(not isinstance(r[2],(float,int)) or not math.isfinite(r[2]) or r[2]<=0 for r in samples):
                raise ValueError("missing independent uncertainty")
    except (KeyError,ValueError,TypeError,IndexError) as e:
        return Decision(True,True,False,str(e))
    return Decision(True,True,True,"qualified source-specific clock and full side/top mapping")

if __name__=="__main__":
    manifest=json.loads(Path(__file__).with_name("cornell-clip-map.v1.json").read_text())
    # No approved camera map is currently pinned in the production manifest.
    print(verdict(manifest))
