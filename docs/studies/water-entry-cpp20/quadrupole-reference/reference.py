"""Rayleigh–Lamb analytic l=2 reference; not a simulated droplet."""
import math
import csv
import sys
R=.20
RHO_L=998.2
RHO_G=1.204
SIGMA=.0728
LOOKAHEAD_PERIODS=3
def omega(l):
    if l<2:raise ValueError("translation and volume modes are not shape oscillations")
    return math.sqrt(l*(l-1)*(l+1)*(l+2)*SIGMA/(R**3*((l+1)*RHO_L+l*RHO_G)))
def ellipsoid(epsilon):
    along=R*(1+epsilon)
    across=R/math.sqrt(1+epsilon)
    return (across,across,along)
if __name__=="__main__":
    om=omega(2)
    tau=2*math.pi/om
    print(f"omega={om:.10g} rad/s period={tau:.10g} s",file=sys.stderr)
    axes=ellipsoid(.02)
    assert abs(math.prod(axes)-R**3)<1e-16
    w=csv.writer(sys.stdout,lineterminator="\n")
    w.writerow(["time_s","normalized_mode_l2","kind"])
    for k in range(129*LOOKAHEAD_PERIODS+1):
        t=tau*k/129
        w.writerow([f"{t:.12g}",f"{math.cos(om*t):.12g}","analytical_inviscid_not_simulated"])
