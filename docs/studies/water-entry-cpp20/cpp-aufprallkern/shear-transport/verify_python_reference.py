"""Independent integer interval reference for compiled variable-row PLIC snapshots."""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path
from fractions import Fraction

exe = Path(sys.argv[1]).resolve(strict=True)
with tempfile.TemporaryDirectory() as work:
    subprocess.run([exe], cwd=work, stdout=subprocess.DEVNULL, check=True)
    with open(Path(work) / "shear_profiles_cpp.csv", newline="") as src:
        rows = list(csv.DictReader(src))
actual = {}
max_alpha = max_velocity = 0.0
for r in rows:
    n, leg, x, y, z = (int(r[k]) for k in ("N", "leg", "x", "y", "z"))
    dt = Fraction(r["dt"])
    if n not in (16, 32) or leg not in (0, 1) or dt not in (Fraction(1,16),Fraction(1,32)):
        raise ValueError(f"unrecognized case {r}")
    key = (n, dt, leg, x, y, z)
    if key in actual:
        raise ValueError("duplicate key")
    actual[key] = r
    # Compute interval occupancy in a common integer lattice of 32 units.
    # No C++ flux, PLIC reconstruction or floating interval integration.
    u = 0 if y < n//4 else 4 if y < n//2 else -6 if z < n//2 else 2
    displacement = u if leg == 0 else 0
    wet = {
        ((5 + displacement + i) % 32)
        for i in range(8)
    }
    px = set(range(x*(32//n), (x+1)*(32//n)))
    ref = len(px & wet) / (32//n)
    max_alpha = max(max_alpha, abs(float(r["alpha"])-ref))
    max_velocity = max(max_velocity, abs(float(r["velocity_tracer_x"])-u/32))
expected = {
    (n, Fraction(1, q), j, x, y, z)
    for n in (16,32) for q in (16,32) for j in (0,1)
    for x in range(n) for y in range(n) for z in (0,n//2)
}
if set(actual)!=expected or not (max_alpha<1e-13 and max_velocity<1e-12):
    raise RuntimeError("C++ variable shear failed independent Python lattice oracle")
print(f"PASS: {len(rows)} generated C++ rows against integer Python oracle; "
      f"max alpha delta={max_alpha:.3e}, max velocity tracer delta={max_velocity:.3e}.")
