"""Root-finding algorithms for boundary value and event-localization problems."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction

from ..ivp import IntegrationError


@dataclass(frozen=True)
class EventBracket:
    """Sign-changing bracket returned at the IEEE-754 time-resolution limit."""

    left: float
    right: float
    left_value: float
    right_value: float
    diagnosis: str = "time_resolution"


def _evaluate_finite(f: Callable[[float], float], x: float) -> float:
    raw_value = f(x)
    if isinstance(raw_value, bool):
        raise TypeError("root function must return a real number")
    value = float(raw_value)
    if not math.isfinite(value):
        raise IntegrationError("root function returned a non-finite value")
    return value


def brentq(
    f: Callable[[float], float],
    a: float,
    b: float,
    tol: float = 1e-12,
    maxiter: int = 100,
    *,
    return_bracket: bool = False,
) -> float | EventBracket:
    """Find a root of a function in a bracketing interval using Brent's method.

    This combines sign-preserving bracketing, midpoint bisection, secant, and
    inverse quadratic interpolation with an asymmetric-ULP midpoint guard so a
    returned float ``mid`` satisfies ``max(abs(mid - lo), abs(hi - mid)) <= tol``
    whenever IEEE-754 resolution allows. When ``lo`` and ``hi`` are adjacent
    floats with spacing exceeding ``tol``, ``return_bracket=True`` returns an
    :class:`EventBracket` with ``diagnosis="time_resolution"``, while the default
    ``return_bracket=False`` returns the endpoint of smaller residual magnitude.
    """
    if not callable(f):
        raise TypeError("f must be callable")
    if isinstance(tol, bool):
        raise TypeError("tol must be a real number")
    tolerance = float(tol)
    if not math.isfinite(tolerance) or tolerance <= 0.0:
        raise ValueError("tol must be positive and finite")
    if not isinstance(maxiter, int) or isinstance(maxiter, bool):
        raise TypeError("maxiter must be an integer")
    if maxiter <= 0:
        raise ValueError("maxiter must be positive")
    if isinstance(a, bool) or isinstance(b, bool):
        raise TypeError("bracket endpoints must be real numbers")
    if not isinstance(return_bracket, bool):
        raise TypeError("return_bracket must be bool")
    left = float(a)
    right = float(b)
    if not math.isfinite(left) or not math.isfinite(right):
        raise ValueError("bracket endpoints must be finite")

    a = left
    b = right
    fa = _evaluate_finite(f, a)
    fb = _evaluate_finite(f, b)
    if fa == 0.0:
        return a
    if fb == 0.0:
        return b
    if (fa > 0.0) == (fb > 0.0):
        raise ValueError("f(a) and f(b) must have different signs (root not bracketed)")

    if abs(fa) < abs(fb):
        a, b = b, a
        fa, fb = fb, fa

    c = a
    fc = fa
    d = c
    bisected = True

    for _ in range(maxiter):
        lo, flo, hi, fhi = (a, fa, b, fb) if a < b else (b, fb, a, fa)
        mid = lo + 0.5 * (hi - lo)
        if not math.isfinite(mid):
            mid = 0.5 * lo + 0.5 * hi
        if max(abs(mid - lo), abs(hi - mid)) <= tolerance:
            exact_tol = Fraction(tolerance)
            exact_mid = Fraction(mid)
            if (
                exact_mid - Fraction(lo) <= exact_tol
                and Fraction(hi) - exact_mid <= exact_tol
            ):
                return mid
        if mid == lo or mid == hi:
            if return_bracket:
                return EventBracket(lo, hi, flo, fhi)
            return lo if abs(flo) <= abs(fhi) else hi

        scale = max(abs(fa), abs(fb), abs(fc))
        u = fa / scale
        v = fb / scale
        w = fc / scale
        try:
            if u != w and v != w and u != v:
                s = (
                    a * (v / (u - v)) * (w / (u - w))
                    + b * (u / (v - u)) * (w / (v - w))
                    + c * (u / (w - u)) * (v / (w - v))
                )
            else:
                s = b - (b - a) * v / (v - u)
        except (ZeroDivisionError, OverflowError):
            s = mid

        guard = b + 0.75 * (a - b)
        if not math.isfinite(guard):
            guard = 0.25 * b + 0.75 * a
        previous = abs(b - c) if bisected else abs(c - d)
        safe = (
            math.isfinite(s)
            and math.isfinite(previous)
            and min(b, guard) < s < max(b, guard)
            and abs(s - b) < 0.5 * previous
            and previous > tolerance
        )
        bisected = not safe
        if bisected:
            s = mid

        fs = _evaluate_finite(f, s)
        if fs == 0.0:
            return s

        d, c, fc = c, b, fb
        if (fa > 0.0) != (fs > 0.0):
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b, fa, fb = b, a, fb, fa

    raise IntegrationError("brentq did not converge within maxiter")


def brent_bracketed(
    f: Callable[[float], float],
    a: float,
    b: float,
    tol: float = 1e-12,
    maxiter: int = 512,
) -> float | EventBracket:
    """Find a root or return an :class:`EventBracket` at the resolution limit."""
    return brentq(f, a, b, tol=tol, maxiter=maxiter, return_bracket=True)


__all__ = ["EventBracket", "brent_bracketed", "brentq"]
