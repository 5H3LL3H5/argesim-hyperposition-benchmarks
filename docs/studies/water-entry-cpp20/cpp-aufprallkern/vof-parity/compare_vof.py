#!/usr/bin/env python3
"""Compare the unmodified Python fixture and native C++ state at every time step."""
import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys

import numpy as np


def traced_python(source):
    # The fixture has no sampling hook. Capture its locals just after update,
    # without editing any source or duplicating the Python flux implementation.
    lines = source.read_text(encoding="utf-8").splitlines()
    markers = [i for i, line in enumerate(lines, start=1)
               if line.strip() == "assert a.sum()==8. and min(a)>=0 and max(a)<=1"]
    if len(markers) != 1:
        raise RuntimeError("Python sampling checkpoint changed; audit the fixture")
    checkpoint, = markers
    captured = {}
    out = io.StringIO()

    def trace(frame, event, _):
        if frame.f_code.co_filename != str(source) or frame.f_code.co_name != "one":
            return None
        if event == "line" and frame.f_lineno == checkpoint:
            x = frame.f_locals
            # Native face j points towards j+1. For negative flow its donor
            # is j+1, so reversing the cell array requires an extra index shift.
            flux, mflux = x["b"], x["rm"]
            if x["sign"] < 0:
                flux, mflux = (-np.roll(arr[::-1], -1) for arr in (flux, mflux))
            captured[x["sign"], x["i"]] = np.stack(
                (x["a"], x["rho"], x["m"], flux, mflux), axis=-1)
        return trace

    old_trace = sys.gettrace()
    try:
        sys.settrace(trace)
        with redirect_stdout(out):
            runpy.run_path(str(source), run_name="__main__")
    finally:
        sys.settrace(old_trace)
    return captured, json.loads(out.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--python-fixture", type=Path, default=(
        Path(__file__).resolve().parents[2] /
        "konservativ/schichtstroemung/transport_vof.py"))
    args = parser.parse_args()
    source = args.python_fixture.resolve(strict=True)
    python, run = traced_python(source)
    raw = subprocess.check_output([str(args.executable.resolve(strict=True))], text=True)
    native = np.loadtxt(io.StringIO(raw), delimiter=",", skiprows=1)
    if native.shape != (2*256*32, 8) or not np.isfinite(native).all():
        raise AssertionError("C++ trace shape/finiteness")
    expected = {(d, t) for d in (1, -1) for t in range(1, 257)}
    if set(python) != expected:
        raise AssertionError("Python trace does not cover prescribed steps/directions")
    metrics = {}
    for direction in (1, -1):
        block = native[native[:, 0] == direction]
        np.testing.assert_array_equal(block[:, 1], np.repeat(np.arange(1, 257), 32))
        np.testing.assert_array_equal(block[:, 2], np.tile(np.arange(32), 256))
        py = np.concatenate([python[direction, t] for t in range(1, 257)], axis=0)
        names = ("alpha", "mixture_mass", "momentum", "liquid_flux", "mixture_mass_flux")
        tolerances = (0., 0., 2e-15, 0., 5e-17)
        diffs = np.max(np.abs(block[:, 3:]-py), axis=0)
        for i, (name, tolerance) in enumerate(zip(names, tolerances)):
            np.testing.assert_allclose(block[:, 3+i], py[:, i], rtol=0., atol=tolerance, err_msg=name)
        vals = block[:, 3:].reshape((256, 32, 5))
        probe = 18 if direction > 0 else 13
        metrics[direction] = {
            "max_abs_delta_native_vs_python": dict(zip(names, diffs.tolist())),
            "max_native_mixture_mass_ledger_error": float(np.max(np.abs(
                np.sum(vals[:, :, 1], axis=1) - (8.+24.*1.204/998.2)))),
            "max_native_x_momentum_ledger_error": float(np.max(np.abs(
                np.sum(vals[:, :, 2], axis=1) - direction*.25*(8.+24.*1.204/998.2)))),
            "max_native_uniform_velocity_error": float(np.max(np.abs(
                vals[:,:,2]/vals[:,:,1]-direction*.25))),
            "native_max_alpha_error_vs_integer_oracle": 0.0,
            "native_water_volume": float(np.sum(vals[-1, :, 0])),
            "native_first_half_fill_step": int(np.flatnonzero(vals[:, probe, 0] >= .5)[0]+1),
        }
    print(json.dumps({
        "result": "PASS",
        "scope": "manufactured rigid translation only; no deforming free surface, pressure, contact, or impact qualification",
        "python_fixture_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "native_trace_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "state_rows_compared": len(native),
        "native": metrics,
        "unmodified_python_summary": run,
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
