#!/usr/bin/env python3
"""Independent CP2-inspired cavity control, not the original benchmark."""
import argparse
import csv
import hashlib
import itertools
import json
import platform
import resource
import time
from pathlib import Path

import numpy as np


def lattice(dim):
    v = np.asarray([
        c for c in itertools.product((-1, 0, 1), repeat=dim)
        if sum(x*x for x in c) <= 2
    ], dtype=np.intp)
    norm2 = (v*v).sum(axis=1)
    w = (np.array([4/9, 1/9, 1/36]) if dim == 2
         else np.array([1/3, 1/18, 1/36]))[norm2]
    index = {tuple(c): j for j, c in enumerate(v)}
    opp = np.asarray([index[tuple(-c)] for c in v])
    np.testing.assert_array_equal(v[opp], -v)
    np.testing.assert_allclose(w.sum(), 1, atol=1e-15, rtol=0)
    np.testing.assert_allclose(v.T @ (w[:, None]*v), np.eye(dim)/3,
                               atol=1e-15, rtol=0)
    return v, w, opp


def eq(rho, vel, c, w):
    cu = np.einsum("...d,qd->...q", vel, c)
    usq = (vel*vel).sum(axis=-1, keepdims=True)
    return rho[..., None]*w*(1 + 3*cu + 4.5*cu*cu - 1.5*usq)


def extract(f, c):
    rho = f.sum(axis=-1)
    vel = np.einsum("...q,qd->...d", f, c) / rho[..., None]
    return rho, vel


def masks(shape, c, span_periodic):
    coord = np.ogrid[tuple(slice(n) for n in shape)]
    result = []
    top = coord[1] == (shape[1]-1)
    for v in c:
        bad = np.zeros(shape, dtype=bool)
        for ax, d in enumerate(v):
            if d == 0 or (span_periodic and ax == 2):
                continue
            bad |= (coord[ax] - d < 0) | (coord[ax] - d >= shape[ax])
        lid = bad & top if v[1] == -1 else np.zeros(shape, dtype=bool)
        result.append((bad, lid))
    return result


def march(shape, periodic, u_lid, tau, steps, checkpoints):
    dim = len(shape)
    c, w, opp = lattice(dim)
    f = np.broadcast_to(w, (*shape, len(c))).copy()
    f2 = np.empty_like(f)
    links = masks(shape, c, periodic)
    rho, vel = extract(f,c)
    initial_mass = rho.sum()
    records = {}
    t = time.perf_counter()
    for step in range(1, steps+1):
        star = f - (f-eq(rho, vel, c, w))/tau
        for j, (v, (bad, lid)) in enumerate(zip(c, links)):
            target = f2[...,j]
            ax = tuple(int(k) for k in np.flatnonzero(v))
            target[:] = (np.roll(star[...,j], [int(v[k]) for k in ax], axis=ax)
                         if ax else star[...,j])
            target[bad] = star[...,opp[j]][bad]
            if v[0] and v[1] == -1:
                target[lid] += 6*w[j]*rho[lid]*v[0]*u_lid
        f,f2 = f2,f
        rho, vel = extract(f,c)
        if step in checkpoints:
            if not (np.isfinite(f).all() and np.min(rho)>0 and np.min(f)>0):
                raise RuntimeError(f"nonphysical population or density at step {step}")
            masserr = float(abs(rho.sum()-initial_mass)/initial_mass)
            if masserr > 1e-9:
                raise RuntimeError(f"mass drift at step {step}: {masserr}")
            records[step] = (rho.copy(), vel.copy(), masserr, float(f.min()))
    return records, time.perf_counter()-t


def quantify(ref, trial, u_lid, midk, sidek):
    def rel2(a,b):
        return float(np.sqrt(np.mean((a-b)**2))/u_lid)
    def maxerr(a,b):
        return float(np.max(np.abs(a-b))/u_lid)
    mid = trial[:,:,midk,:2]
    side = trial[:,:,sidek,:2]
    # Avoid the two lid corners. The top cell center is h/2 from the moving lid.
    near = (slice(3,-3), -1)
    return {
        "mid_plane_xy_rms_over_U": rel2(ref,mid),
        "mid_plane_xy_max_over_U": maxerr(ref,mid),
        "near_side_plane_xy_rms_over_U": rel2(ref,side),
        "near_lid_mid_plane_ux_rms_over_U": rel2(ref[near+(0,)],mid[near+(0,)]),
        "near_lid_near_side_plane_ux_rms_over_U": rel2(ref[near+(0,)],side[near+(0,)]),
        "max_spanwise_velocity_over_U": float(abs(trial[...,2]).max()/u_lid),
        "z_variation_xy_max_over_U": float(np.max(np.ptp(trial[...,:2],axis=2))/u_lid),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("result"))
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    args=parser.parse_args()
    cfg=json.loads(args.config.read_text())
    n,nz,steps,ulid,re=(cfg[k] for k in ("nx","nz","steps","wall_speed","reynolds"))
    if not (8 <= n <= 40 and 4 <= nz <= 20 and 1 <= steps <= 4000):
        parser.error("bounded pilot only")
    if n != cfg["ny"] or not (0 < ulid < 0.1) or not (0 < re <= 60):
        parser.error("require square xy cavity, subsonic lid and 0 < Re <= 60")
    checks=tuple(cfg["checkpoints"])
    assert sorted(set(checks)) == list(checks) and checks[-1] == steps and checks[0]>0
    nu=ulid*n/re
    tau=0.5+3*nu
    assert 0.5 < tau < 2
    assert nz%2==1  # central symmetry plane coincides with one cell center
    c2,w2,_=lattice(2)
    c3,w3,_=lattice(3)
    G=np.stack([(c3[:,:2] == v).all(axis=1) for v in c2])
    np.testing.assert_allclose(G @ w3,w2,atol=2e-16,rtol=0)
    rho=np.array([1.0,1.1])
    u2=np.array([[0.016,-0.01], [0.02,0.013]])
    u3=np.c_[u2,[0,0]]
    eqerr=float(abs(eq(rho,u3,c3,w3) @ G.T-eq(rho,u2,c2,w2)).max())
    assert eqerr < 1e-15
    runs={}
    times={}
    runs["d2q9"],times["d2q9"]=march((n,n),False,ulid,tau,steps,checks)
    runs["d3q19_periodic"],times["d3q19_periodic"]=march((n,n,nz),True,ulid,tau,steps,checks)
    mid=nz//2
    side=1
    summary={}
    tol=cfg["periodic_normalized_tolerance"]
    for s in checks:
        rho2,u,*_=runs["d2q9"][s]
        rho3,v,*_=runs["d3q19_periodic"][s]
        m=quantify(u,v,ulid,mid,side)
        m["mid_plane_density_max_abs"]=float(np.abs(rho2-rho3[:,:,mid]).max())
        summary[str(s)]={"time_U_over_L":s*ulid/n, "periodic_control":m}
        if max(m.values())>tol:
            raise RuntimeError(f"periodic reduction not verified at step {s}: {m}")
    runs["d3q19_solid_endwalls"],times["d3q19_solid_endwalls"]=march((n,n,nz),False,ulid,tau,steps,checks)
    for step in checks:
        d=summary[str(step)]
        rho2,u,*_=runs["d2q9"][step]
        rho3,v,*_=runs["d3q19_solid_endwalls"][step]
        d["solid_endwalls"]=quantify(u,v,ulid,mid,side)
        d["solid_endwalls"]["mirror_parity_xy_max_over_U"]=float(np.abs(v[...,:2]-v[:,:,::-1,:2]).max()/ulid)
        d["solid_endwalls"]["mirror_parity_z_max_over_U"]=float(np.abs(v[...,2]+v[:,:,::-1,2]).max()/ulid)
        d["run_health"]={k:{"relative_mass_error":m[step][2],"minimum_population":m[step][3]}
                           for k,m in runs.items()}
    y=n-1
    _,u,*_=runs["d2q9"][steps]
    _,v,*_=runs["d3q19_periodic"][steps]
    _,s,*_=runs["d3q19_solid_endwalls"][steps]
    result={
      "scope":"small exploratory CP2-inspired independent pilot; not ARGESIM CP2 or 3D fluid validation",
      "config":cfg, "lattice_units":{"viscosity":nu,"tau":tau,"mach":float(ulid*np.sqrt(3)),
                                     "normalized_span":nz/n,"lid_height":n,
                                     "near_lid_y_over_L":(y+0.5)/n},
      "provenance":{"python":platform.python_version(),"numpy":np.__version__,
                    "script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    "config_sha256":hashlib.sha256(args.config.read_bytes()).hexdigest()},
      "quadrature_projected_weights_and_nonzero_equilibrium_pass":True,
      "equilibrium_projection_max_abs":eqerr,
      "periodic_control_pass":True,
      "checkpoints":summary, "wall_time_seconds":times,
      "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    out=args.out
    out.mkdir(parents=True,exist_ok=False)
    (out/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    with (out/"near_lid_profile.csv").open("w",newline="") as g:
        w=csv.writer(g)
        w.writerow(["step","x_over_L","y_over_L","ux_2d_over_U","ux_3d_periodic_mid_over_U",
                    "ux_3d_solid_mid_over_U","ux_3d_solid_near_side_over_U"])
        for i in range(3,n-3):
            w.writerow([steps,(i+.5)/n,(y+.5)/n,u[i,y,0]/ulid,v[i,y,mid,0]/ulid,
                        s[i,y,mid,0]/ulid,s[i,y,side,0]/ulid])
    fields={}
    for step in checks:
        for name,val in runs.items():
            fields[f"{name}_velocity_step{step}"]=val[step][1]
            fields[f"{name}_density_step{step}"]=val[step][0]
    np.savez_compressed(out/"fields.npz",**fields)
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__ == "__main__":
    main()
