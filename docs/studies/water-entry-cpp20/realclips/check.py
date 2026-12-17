import copy
import hashlib
import json
from pathlib import Path
import sys
root=Path(__file__).parent
manifest=json.loads((root/"cornell-clip-map.v1.json").read_text())
audit=json.loads((root.parent/"cpp-aufprallkern/media-audit/audit-playback.json").read_text())
def match(m,data):
    if m["decoded_zero_based_inclusive"]!=data["analyzed_decoded_indices_inclusive"]:
        raise ValueError("unverified editorial interval")
    if len(m["assets"])!=2:
        raise ValueError("need both source versions")
    audit_items={a["name"]:a for a in data["files"]}
    for a in m["assets"]:
        r=audit_items.pop(a["name"],None)
        if not r or a["sha256"]!=r["sha256"] or a["decoded_frames"]!=r["decoded_frames"]:
            raise ValueError("version identity mismatch")
    if audit_items or m["panel_map"]!={"B-I":{"side":"phil_side","top":"phil_top"},"B-II":{"side":"phob_side","top":"phob_top"}}:
        raise ValueError("unverified clip mapping")
    if m["physical_time_status"]!="HOLD":
        raise ValueError("static manifest alone cannot admit physical clock")
def verify_assets(m,media):
    for a in m["assets"]:
        p=media/a["name"]
        if p.stat().st_size!=a["bytes"]:raise ValueError("original length mismatch")
        with p.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
        if digest!=a["sha256"]:raise ValueError("original SHA-256 mismatch")
match(manifest,audit)
for key,val in (("decoded_zero_based_inclusive",[1021,1176]),("physical_time_status","PASS"),("assets",manifest["assets"][:1])):
    bad=copy.deepcopy(manifest)
    bad[key]=val
    try:match(bad,audit)
    except ValueError:pass
    else:raise RuntimeError("negative manifest accepted")
if len(sys.argv)!=2:raise ValueError("supply private original-media directory")
verify_assets(manifest,Path(sys.argv[1]))
print("M71 PASS: SHA-256/size of both original exports, audited 157-picture clip, four pane labels; no physical clock claim")
