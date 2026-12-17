"""Independent, deterministic, dimensionless C18-style teaching data.

No measurement, digitization, or published fitted coefficient is an input.
All generation uses integer fixed point, making the canonical CSV portable.
"""
from __future__ import annotations

import hashlib

GENERATOR = "C18-SYNTHETIC-v1"
SCALE = 1_000_000
SAMPLES = 2000
SEEDS = (173, 941)


def recording(seed: int, *, nonlinear: bool = True):
    """Return 100-Hz input/output in integer millionths (not physical units)."""
    if type(seed) is not int or not 0 < seed < 2**32:
        raise ValueError("seed must be an integer in [1, 2**32)")
    state = seed
    u, y = [0], [0, 0]
    for i in range(1, SAMPLES):
        if i % 17 == 1:
            state = (1664525 * state + 1013904223) % 2**32
            target = 100_000 + (state >> 8) * 800_001 // 2**24
        u.append((3 * u[-1] + target) // 4)
    for i in range(2, SAMPLES):
        term = 25 * u[i] * u[i] // SCALE if nonlinear else 0
        y.append((60 * y[-1] - 15 * y[-2] + 20 * u[i] + 10 * u[i-1] + term) // 100)
    return tuple(u), tuple(y)


def _decimal(value: int) -> str:
    return f"{value // SCALE}.{value % SCALE:06d}"


def csv_bytes() -> bytes:
    """Canonical combined CSV; exact bytes generated without external data."""
    u, y = recording(SEEDS[0])
    v, z = recording(SEEDS[1])
    rows = ["time_s,training_thickening,training_force,validation_thickening,validation_force"]
    for i in range(SAMPLES):
        rows.append(f"{i//100}.{i%100:02d}," + ",".join(_decimal(x) for x in (u[i], y[i], v[i], z[i])))
    return ("\n".join(rows) + "\n").encode("ascii")


def csv_sha256() -> str:
    return hashlib.sha256(csv_bytes()).hexdigest()
