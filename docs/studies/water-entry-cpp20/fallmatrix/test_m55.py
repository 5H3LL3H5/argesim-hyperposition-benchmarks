import json
import math
from initial_state import DEFAULT,start,propagate_to_contact
d=json.loads(DEFAULT.read_text())
n=0
for p in d["profiles"].values():
    i=p["inputs_SI"]
    D,u,g,du=map(float,(i["diameter"],i["impact_speed_nominal"],i["gravity"],i["impact_speed_spread"]))
    for speed in (u-du,u,u+du):
        direct=start(D,speed,g)
        assert direct.center_m==D/2 and direct.lower_gap_m==0 and direct.velocity_m_s==-speed
        assert direct.phase=="contact" and direct.t_s==0.
        for pieces in (1,7,23):
            s=start(D,speed,g,.0125)
            for _ in range(pieces):
                was_dt=.0125/(pieces-.5)
                s,left=propagate_to_contact(s,D,g,was_dt)
            assert s.phase=="contact" and abs(s.t_s)<5e-17 and s.lower_gap_m==0.
            assert abs(s.velocity_m_s+speed)<5e-15 and left>0
            n+=1
try: start(D,u,g,u/g)
except ValueError: pass
else: raise AssertionError("unqualified backward-to-release extrapolation admitted")
print(f"M55 PASS: {n} event-split cases reproduce exact contact state and speed limits; no inferred release height")
