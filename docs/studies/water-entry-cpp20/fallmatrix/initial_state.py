"""B-I/B-II initialization at contact; no release height is inferred."""
from dataclasses import dataclass
import argparse
import json
import math
from pathlib import Path
DEFAULT=Path(__file__).with_name("B-I_B-II-SI.v1.json")
@dataclass(frozen=True)
class State:
    t_s: float
    center_m: float
    lower_gap_m: float
    velocity_m_s: float
    phase: str

def start(diameter,u,g,precontact_window_s=0.):
    if not all(math.isfinite(x) for x in (diameter,u,g,precontact_window_s)):
        raise ValueError("nonfinite initialization")
    if min(diameter,u,g)<=0 or not 0<=precontact_window_s<u/g:
        raise ValueError("invalid contact or backward ballistic window")
    if precontact_window_s==0.:
        return State(0.,diameter/2,0.,-u,"contact")
    tau=precontact_window_s
    gap=tau*(u-.5*g*tau)
    return State(-tau,diameter/2+gap,gap,-u+g*tau,"precontact_fixture")

def propagate_to_contact(s,diameter,g,dt):
    if s.phase!="precontact_fixture" or not math.isfinite(dt) or dt<=0 or s.lower_gap_m<=0 or s.velocity_m_s>=0:
        raise ValueError("not a forward precontact propagation")
    if s.lower_gap_m+s.velocity_m_s*dt-.5*g*dt*dt>0:
        gap=s.lower_gap_m+s.velocity_m_s*dt-.5*g*dt*dt
        return State(s.t_s+dt,diameter/2+gap,gap,s.velocity_m_s-g*dt,s.phase),0.
    # Stable quadratic root; stop at event and preserve the time remainder
    # for the fluid/body integrator. Never propagate the air model underwater.
    v=-s.velocity_m_s
    root=2*s.lower_gap_m/(v+math.sqrt(v*v+2*g*s.lower_gap_m))
    return State(s.t_s+root,diameter/2,0.,s.velocity_m_s-g*root,"contact"),max(0.,dt-root)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("case",choices=("B-I","B-II"))
    p.add_argument("--precontact-fixture",type=float,default=0.)
    a=p.parse_args()
    d=json.loads(DEFAULT.read_text())["profiles"][a.case]["inputs_SI"]
    print(start(float(d["diameter"]),float(d["impact_speed_nominal"]),float(d["gravity"]),a.precontact_fixture))
