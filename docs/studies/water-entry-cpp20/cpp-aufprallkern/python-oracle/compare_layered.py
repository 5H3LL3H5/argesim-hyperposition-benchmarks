"""Run unchanged Python oracle vs the compiled C++ launcher; NumPy is only for the oracle."""
import argparse
import csv
import math
from pathlib import Path
import subprocess
import sys
import tempfile

def read(path):
    with open(path, newline="") as fp:
        rows = list(csv.reader(fp))
    return rows[0], [list(map(float, r)) for r in rows[1:]]

parser = argparse.ArgumentParser()
parser.add_argument("lab", type=Path)
args = parser.parse_args()
lab = args.lab.resolve()
with tempfile.TemporaryDirectory() as work:
    where = Path(work)
    subprocess.run([sys.executable, Path(__file__).with_name("layered_ns.py").resolve()],
                   cwd=where, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([lab, "--run", "layered-fv"], cwd=where, check=True)
    total = 0
    for n in (16, 32, 64):
        pa, a = read(where / f"layered-{n}.csv")
        pb, b = read(where / f"layered-cpp-{n}.csv")
        if pa != pb or len(a) != n or len(b) != n:
            raise RuntimeError(f"Mismatched schema or mesh at N={n}")
        if any(len(x) != 7 or not all(math.isfinite(v) for v in x) for x in a + b):
            raise RuntimeError(f"Invalid field values at N={n}")
        maximum = max(abs(x-y) for ra, rb in zip(a, b) for x, y in zip(ra, rb))
        if maximum >= 2e-13:
            raise RuntimeError(f"Port discrepancy at N={n}: {maximum}")
        print(f"N={n}: max field delta Python/C++ {maximum:.9e} ({7*n} samples)")
        total += 7*n
    print(f"PASS: {total} reference comparisons; no Python in the C++ launcher.")
