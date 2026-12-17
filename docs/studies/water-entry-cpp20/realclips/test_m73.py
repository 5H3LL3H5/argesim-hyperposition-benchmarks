import copy
import hashlib
import json
from pathlib import Path
from time_gate import verdict
c=json.loads(Path(__file__).with_name("cornell-clip-map.v1.json").read_text())
def data(obj):
    b=json.dumps(obj).encode()
    return b,(hashlib.sha256(b).hexdigest(),)
lo,hi=c["decoded_zero_based_inclusive"]
t=[[i,0.0014*(i-lo),0.0007] for i in range(lo,hi+1)]
synthetic={"basis":"original_camera_timestamps","clip_revision":c["clip_revision"],
    "media_sha256":{a["role"]:a["sha256"] for a in c["assets"]},"views":{"side":t,"top":t}}
assert not verdict(c).absolute_physical
assert verdict(c).ordinal_events and verdict(c).elapsed_playback_report
assert not verdict(c,data(synthetic)[0],()).absolute_physical
assert verdict(c,*data(synthetic)).absolute_physical # injected qualified fixture, never a project input
for basis in ("best_effort_pts","nominal_800_fps","nominal_800_fps_plus_single_impact_anchor"):
    o=copy.deepcopy(synthetic)
    o["basis"]=basis
    assert not verdict(c,*data(o)).absolute_physical
o=copy.deepcopy(synthetic)
o["views"]["side"][5][1]=o["views"]["side"][4][1]
assert not verdict(c,*data(o)).absolute_physical
for key,value in (("clip_revision","other"),("media_sha256",{}),("views",{"side":t})):
    o=copy.deepcopy(synthetic)
    o[key]=value
    assert not verdict(c,*data(o)).absolute_physical
print("M73 PASS: nominal fps/playback and invalid mappings fail closed; ordinal and labeled playback statements kept separate; actual Cornell clock HOLD")
