"""Produce/check pinned SI profiles; independently compare the native template."""
import argparse
import csv
from decimal import Decimal as D,getcontext
import json
from pathlib import Path
import subprocess
getcontext().prec=40
base=Path(__file__).parent
manifest=base/"B-I_B-II-SI.v1.json"
ap=argparse.ArgumentParser()
ap.add_argument("--write",action="store_true")
ap.add_argument("--native",type=Path)
ns=ap.parse_args()
with (base/"B-I_B-II.csv").open(encoding="utf-8") as f:
    data={a["id"]:a for a in csv.DictReader(f)}
out={"schema":"billiard-water-entry-si/1","source_matrix":"B-I_B-II.csv","profiles":{}}
for case in ("B-I","B-II"):
    val=lambda name:D(data[name][case])
    diam=val("diameter");density=val("water_density");kin=val("water_kinematic_viscosity")
    dynamic=D("0.0010021928")
    assert dynamic==density*kin
    sigma=val("surface_tension");g=val("gravity")
    def nondim(u):
        # Independent definitions using dynamic viscosity and force/weight scales.
        inertial_force=density*u*u*diam*diam
        return float(density*u*diam/dynamic),float(inertial_force/(sigma*diam)),float((inertial_force/(density*g*diam**3)).sqrt())
    u=val("impact_speed_nominal");du=val("impact_speed_spread")
    vs=[nondim(v) for v in (u-du,u,u+du)]
    r=diam/2
    m=D("3.141592653589793238462643383279502884197")*D(4)*r**3*val("solid_density")/3
    assert abs(m-val("solid_mass"))<D("0.00000003")
    out["profiles"][case]={
        "inputs_SI":{k:str(val(k)) for k in ("diameter","solid_density","impact_speed_nominal",
        "impact_speed_spread","rotation","static_wetting_angle","angle_reported_spread",
        "water_density","water_kinematic_viscosity","surface_tension","gravity")},
        "solid_mass_kg":float(m),"nondimensional_D":{k:{"min":vs[0][j],"nominal":vs[1][j],"max":vs[2][j]}
        for j,k in enumerate(("Re","We","Fr"))},
        "reference_execution_admitted":False,"absolute_time_validation_admitted":False}
    assert D(data["caption_conflict_reported_Fr"][case])!=D(str(vs[1][2]))
raw=json.dumps(out,indent=2)+"\n"
if ns.write:manifest.write_text(raw,encoding="utf-8")
assert manifest.read_text(encoding="utf-8")==raw
for case,p in out["profiles"].items():
    print(f"{case} mass_kg={p['solid_mass_kg']:.10f}")
    for k,v in p["nondimensional_D"].items():
        print(f"  {k}_D: {v['nominal']:.8g} ({v['min']:.8g} to {v['max']:.8g}, speed variation only)")
if ns.native:
    log=subprocess.check_output([ns.native.resolve()],text=True)
    seen=set()
    for line in log.splitlines():
        bits=line.split()
        if bits[0] not in out["profiles"]:continue
        assert bits[0] not in seen
        seen.add(bits[0])
        row=out["profiles"][bits[0]]
        values=dict(x.split("=") for x in bits[1:])
        assert abs(float(values["mass_kg"])/row["solid_mass_kg"]-1.)<2e-10
        for k in ("Re","We","Fr"):
            a=float(values[k+"_D"]); b=row["nondimensional_D"][k]["nominal"]
            # The older native fixture used conventional standard gravity.
            if k=="Fr":a*=float((D("9.80665")/D("9.81")).sqrt())
            assert abs(a/b-1.)<2e-10
        assert float(values["angle_deg"])==float(row["inputs_SI"]["static_wetting_angle"])
    assert "NOT ADMITTED" in log
    assert seen==set(out["profiles"])
    print("M52 PASS: independently derived scales agree with both native cases after explicit gravity-convention conversion")
