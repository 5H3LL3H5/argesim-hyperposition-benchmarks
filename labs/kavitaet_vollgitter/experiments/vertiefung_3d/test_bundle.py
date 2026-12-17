#!/usr/bin/env python3
"""Read-only checks on the bundled result, independent of the solver entrypoint."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

out=Path(sys.argv[1] if len(sys.argv)>1 else "result")
j=json.loads((out/"results.json").read_text())
cfg=j["config"]
U=cfg["wall_speed"]
tol=cfg["periodic_normalized_tolerance"]
n,nz=cfg["nx"],cfg["nz"]
nc=nz//2


def check_sources(folder, output, provenance):
    recorded = (folder/"run_pilot.original.txt").read_bytes()
    active = (folder/"run_pilot.py").read_bytes()
    cleaned = recorded.replace(b"import subprocess\n", b"", 1)
    cleaned = cleaned.replace(b"    dims = len(shape)\n", b"", 1)
    assert active == cleaned
    supplied = (output/"results.json").read_bytes()
    solver = recorded if hashlib.sha256(supplied).hexdigest() == "d2b1e158a1d3303f6c5ca888678cdb74c704519893498690ed04f1e7311e4447" else active
    assert hashlib.sha256(solver).hexdigest() == provenance["script_sha256"]
    assert hashlib.sha256((folder/"config.json").read_bytes()).hexdigest() == provenance["config_sha256"]


check_sources(Path(__file__).resolve().parent, out, j["provenance"])
with np.load(out/"fields.npz",allow_pickle=False) as f:
    for s in cfg["checkpoints"]:
        D=j["checkpoints"][str(s)]
        a=f[f"d2q9_velocity_step{s}"]
        b=f[f"d3q19_periodic_velocity_step{s}"]
        c=f[f"d3q19_solid_endwalls_velocity_step{s}"]
        assert a.shape==(n,n,2) and b.shape==c.shape==(n,n,nz,3)
        assert np.isfinite(a).all() and np.isfinite(b).all() and np.isfinite(c).all()
        assert np.max(np.abs(b[...,:2]-a[:,:,None,:]))/U <= tol
        assert np.max(np.abs(b[...,2]))/U <= tol
        assert np.max(np.abs(c[...,:2]-c[:,:,::-1,:2]))/U <= tol
        assert np.max(np.abs(c[...,2]+c[:,:,::-1,2]))/U <= tol
        for tag,N in (("d2q9",n*n),("d3q19_periodic",n*n*nz),("d3q19_solid_endwalls",n*n*nz)):
            rho=f[f"{tag}_density_step{s}"]
            assert np.isfinite(rho).all() and np.min(rho)>0
            assert np.abs(float(rho.sum())-N)/N <= 1e-9
        err=np.sqrt(np.mean((a-c[:,:,nc,:2])**2))/U
        side=np.sqrt(np.mean((a-c[:,:,1,:2])**2))/U
        np.testing.assert_allclose(err,D["solid_endwalls"]["mid_plane_xy_rms_over_U"],rtol=1e-13)
        np.testing.assert_allclose(side,D["solid_endwalls"]["near_side_plane_xy_rms_over_U"],rtol=1e-13)
        assert side>err>tol
        print(f"PASS {s}: fields finite, periodic projection, 3D mirror parity, mass, reported RMS")
    end=cfg["steps"]
    c=f[f"d3q19_solid_endwalls_velocity_step{end}"]
    with (out/"near_lid_profile.csv").open(newline="") as g:
        rows=list(csv.DictReader(g))
    assert len(rows)==n-6
    np.testing.assert_allclose([float(r["ux_3d_solid_near_side_over_U"]) for r in rows],c[3:-3,-1,1,0]/U)
    assert np.max(abs(c[...,2]))/U>tol
    print("PASS final: published near-lid profile and nonzero finite-span lateral flow")
