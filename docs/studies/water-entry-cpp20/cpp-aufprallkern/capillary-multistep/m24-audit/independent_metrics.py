"""Independently verify and summarize M24/M25 traces produced by suite.sh."""
import csv
import hashlib
import math
from pathlib import Path
import sys
DATA=Path(sys.argv[1])
TAU=math.sqrt(998.2*.20**3/.0728)
CAP=.20/TAU
for f in sorted(DATA.glob("*.csv")):
    with f.open("rb") as fp:
        print(f"sha256 {hashlib.file_digest(fp,'sha256').hexdigest()} {f.name}")
metrics={}
for name,count in (("trial-24-128",128),("corner-24-128",128),("trial-24-256",256),("trial-24-512",512),("trial-32-256",256)):
    with (DATA/(name+".csv")).open() as fp:
        rows=[{k:float(v) for k,v in x.items()} for x in csv.DictReader(fp)]
    expected=121 if name=="trial-24-128" else count
    if len(rows)!=expected:raise ValueError(f"{name} incomplete: {len(rows)} instead of {expected}")
    for k,row in enumerate(rows,1):
        for v in row.values():
            if not math.isfinite(v):raise ValueError("nonfinite trace")
        if row["step"]!=k or abs(row["t_post_s"]-TAU*k/count)>1e-14:
            raise ValueError(f"{name} bad time axis")
        if min(row["water_kg"],row["air_kg"],row["height_sources"])<=0:
            raise ValueError(f"{name} missing phase or source")
        if abs(abs(row["jump_Pa"]/.728-1.)-row["err_jump_rel"])>2e-14:
            raise ValueError(f"{name} pressure error not reproducible")
    quantities={k:max(r[k] for r in rows) for k in ("err_jump_rel","drift_moment_rel","max_u_m_s","water_err_rel","air_err_rel","gcl_used","max_out","omitted_jump")}
    status="HOLD_EXPECTED" if expected<count else "FULL"
    verdict=(.05,.001,.05*CAP,1e-12,1e-12,32*math.ulp(1.),1.,1e-14)
    if any(v<0 or v>limit for v,limit in zip(quantities.values(),verdict)):
        raise ValueError(f"{name} exceeded predeclared bound")
    log=(DATA/(name+".txt")).read_text()
    if status=="FULL" and "terminal_height_sources=" not in log:raise ValueError("terminal curvature verification absent")
    if status=="HOLD_EXPECTED" and "stop=unresolved donor normal accepted_before_stop=121" not in log:
        raise ValueError("known negative outcome not reproduced")
    metrics[name]=quantities
    print(name,status, f"steps={len(rows)} end_s={rows[-1]['t_post_s']:.11f}",
          f"peak_speed_m_s={quantities['max_u_m_s']:.10g} normalized_speed={quantities['max_u_m_s']/CAP:.9g}",
          f"max_jump_rel={quantities['err_jump_rel']:.8g} max_moment_rel={quantities['drift_moment_rel']:.8g}",
          f"water_rel={quantities['water_err_rel']:.3g} gas_rel={quantities['air_err_rel']:.3g} gcl={quantities['gcl_used']:.3g}")
for tag,x,y in (("time_only","trial-24-256","trial-24-512"),("grid_only","trial-24-256","trial-32-256")):
    u=metrics[x]["max_u_m_s"];v=metrics[y]["max_u_m_s"]
    du,dv=metrics[x]["err_jump_rel"],metrics[y]["err_jump_rel"]
    print(f"{tag}: speed_ratio={v/u:.9g} jump_error_ratio={dv/du:.9g}")
if metrics["trial-32-256"]["max_u_m_s"]>metrics["trial-24-256"]["max_u_m_s"]:
    print("NO spurious-speed convergence demonstrated under spatial refinement")
print("Qualified observations only: isolated static drop, no impact admission.")
