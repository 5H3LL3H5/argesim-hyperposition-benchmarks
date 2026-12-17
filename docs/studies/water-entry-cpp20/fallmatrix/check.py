"""Check M51 evidence typing and simple derived quantities. No solver launch."""
import csv
import math
from pathlib import Path
p=Path(__file__).with_name("B-I_B-II.csv")
rows=list(csv.DictReader(p.open(encoding="utf-8")))
assert len(rows)==len({r["id"] for r in rows})
by={r["id"]:r for r in rows}
assert {r["kind"] for r in rows}=={"reported","derived","assumed","observed","unknown","conflict"}
for row in rows:
    assert row["source"] and row["limitation"] and row["unit"]
    for c in ("B-I","B-II"):
        assert bool(row[c])==(row["kind"]!="unknown")
        if row["kind"] in {"derived","assumed"}:
            assert math.isfinite(float(row[c]))
for c in ("B-I","B-II"):
    val=lambda name:float(by[name][c])
    expect=math.pi*val("diameter")**3*val("solid_density")/6
    assert abs(val("solid_mass")-expect)<3e-8
    assert abs(val("roughness_m")-val("roughness_ratio")*val("diameter"))<1e-14
    fr=val("impact_speed_nominal")/math.sqrt(val("gravity")*val("diameter"))
    assert abs(fr-val("caption_conflict_reported_Fr"))>2.
assert by["video_to_camera_frame_map"]["kind"]=="unknown"
assert by["static_wetting_angle"]["B-I"]!=by["caption_conflict_static_angle"]["B-I"]
print(f"M51 PASS: {len(rows)} typed case fields, all unknowns blank, illustrative source contradictions stay separate")
