"""Verify the benign prescribed-velocity control, not coupled M27."""
import argparse
import csv
import math
from pathlib import Path


def cross(rows, name):
    points = [(float(r["s"]), float(r[name])) for r in rows if r[name].lower() != "nan"]
    for (x,a),(y,b) in zip(points,points[1:]):
        if a >= 0 > b:
            return x+(y-x)*a/(a-b)
    raise ValueError(f"{name} did not cross")


def report(path,nt):
    with path.open(newline="") as stream:
        r = list(csv.DictReader(stream))
    assert len(r) == 1+nt*5//16
    assert cross(r,"analytic")==.25
    assert max(float(v["max_gcl"]) for v in r)<3e-16
    assert max(float(v["volume_error"]) for v in r)<1e-12
    ref = cross(r,"sampled_native")
    adv = cross(r,"advected_native")
    pairs = [(float(v["sampled_native"]),float(v["advected_native"]))
             for v in r if math.isfinite(float(v["sampled_native"]))]
    assert len(pairs)==21
    rms = math.sqrt(sum((a-b)**2 for a,b in pairs)/len(pairs))
    return ref,adv,2*math.pi*(adv-ref),rms


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    folder=parser.parse_args().results
    prev={}
    for n in (16,24):
        for nt in (64,128):
            ref,adv,delta,rms = report(folder/f"{n}-{nt}.csv",nt)
            assert abs(adv-ref)<.01
            if n==16:prev[nt]=rms
            else:assert rms<prev[nt]/3
            print(f"N={n:2d} steps/period={nt:3d} sampled_zero={ref:.10f} advected_zero={adv:.10f} "
                  f"phase_vs_sampled_rad={delta:+.7f} rms_vs_sampled={rms:.7g}")
if __name__=="__main__":
    main()
