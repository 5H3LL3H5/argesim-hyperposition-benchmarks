"""Blind textbook reconstruction for I_3: Safeguarded Brent-Dekker root finder."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from typing import Callable


MACHINE_EPSILON = 2.0**-52
UNIT_ROUNDOFF = 2.0**-53


@dataclass(frozen=True)
class EventBracket:
    """Bracket returned when IEEE-754 ULP resolution limit is reached."""

    lo: float
    hi: float
    flo: float
    fhi: float
    diagnosis: str = "time_resolution"


def brent_dekker_ulp(
    func: Callable[[float], float],
    a: float,
    b: float,
    *,
    tol: float = 1e-12,
    maxiter: int = 100,
    return_bracket: bool = False,
) -> float | EventBracket:
    """Safeguarded Brent-Dekker root finder with ULP guard (alg:I_3_brent)."""
    if tol <= 0.0 or not math.isfinite(tol):
        raise ValueError("tol must be finite and > 0")
    if maxiter <= 0:
        raise ValueError("maxiter must be positive")
    fa = float(func(a))
    fb = float(func(b))
    if not (math.isfinite(fa) and math.isfinite(fb)):
        raise ValueError("Function evaluations at bracket endpoints must be finite")
    if fa == 0.0:
        return float(a)
    if fb == 0.0:
        return float(b)
    if (fa > 0.0) == (fb > 0.0):
        raise ValueError("Bracket endpoints must have opposite signs")

    if abs(fa) < abs(fb):
        a, b = b, a
        fa, fb = fb, fa
    c, fc = a, fa
    d = c
    bisected = True
    tol_frac = Fraction(tol)

    for _ in range(maxiter):
        if a < b:
            alo, flo, ahi, fhi = a, fa, b, fb
        else:
            alo, flo, ahi, fhi = b, fb, a, fa
        m = alo + 0.5 * (ahi - alo)

        # Asymmetric tolerance test guarded against IEEE-754 rounding artifacts
        if max(abs(m - alo), abs(ahi - m)) <= tol:
            f_alo, f_m, f_ahi = Fraction(alo), Fraction(m), Fraction(ahi)
            if (f_m - f_alo) <= tol_frac and (f_ahi - f_m) <= tol_frac:
                return float(m)

        # IEEE-754 floating-point resolution limit
        if m == alo or m == ahi:
            if return_bracket:
                return EventBracket(alo, ahi, flo, fhi, "time_resolution")
            return float(alo if abs(flo) <= abs(fhi) else ahi)

        scale = max(abs(fa), abs(fb), abs(fc))
        u, v, w = fa / scale, fb / scale, fc / scale
        s = math.nan
        if u != v and u != w and v != w:
            s = (
                a * (v / (u - v)) * (w / (u - w))
                + b * (u / (v - u)) * (w / (v - w))
                + c * (u / (w - u)) * (v / (w - v))
            )
        elif v != u:
            s = b - (b - a) * (v / (v - u))

        previous = abs(b - c) if bisected else abs(c - d)
        guard = b + 0.75 * (a - b)
        lo_g, hi_g = min(b, guard), max(b, guard)
        safe = (
            math.isfinite(s)
            and math.isfinite(previous)
            and (lo_g < s < hi_g)
            and abs(s - b) < 0.5 * previous
            and previous > tol
        )
        if not safe:
            s = m
            bisected = True
        else:
            bisected = False

        fs = float(func(s))
        if not math.isfinite(fs):
            raise ValueError("Function evaluation during Brent step was non-finite")
        if fs == 0.0:
            return float(s)

        d = c
        c, fc = b, fb
        if (fa > 0.0) != (fs > 0.0):
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b = b, a
            fa, fb = fb, fa

    raise RuntimeError("Brent-Dekker exceeded maxiter without converging")
