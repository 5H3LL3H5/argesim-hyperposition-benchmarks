"""Exact periodic x-shear fixture for x-velocity dual cells. Unit span in z."""
from collections import defaultdict
from fractions import Fraction as F
from math import floor, ceil


def remap(start, period, strips, velocity):
    """strips: (height, displacement, ((x0, x1, density), ...)).

    Heights partition the unit transverse extent. Intervals partition the
    periodic x-domain of each strip. 'start' is the left face of dual cell 0.
    """
    exact = (int, F)
    if (type(period) is not int or not 2 <= period <= 64
            or type(start) not in exact or not 0 <= start < 1
            or len(velocity) != period or any(type(u) not in exact for u in velocity)
            or not 1 <= len(strips) <= 64):
        raise ValueError("invalid bounded grid")
    if sum(h for h, _, _ in strips) != 1:
        raise ValueError("transverse heights do not cover the face")
    before, after = [F(0)]*period, [F(0)]*period
    before_v, after_v = before.copy(), after.copy()
    p = before.copy()
    face = defaultdict(F)
    volume_flux = defaultdict(F)
    start = F(start)
    for count, (h, shift, line) in enumerate(strips):
        if (type(h) not in exact or h <= 0 or type(shift) not in exact
                or abs(shift) >= 1 or not 1 <= len(line) <= 128):
            raise ValueError("invalid strip")
        expected = 0
        for a,b,rho in line:
            if (any(type(q) not in exact for q in (a,b,rho))
                    or a != expected or not a < b <= period or rho <= 0):
                raise ValueError("invalid interval partition")
            expected = b
            for i in range(floor(a-start), ceil(b-start)):
                l = max(a, start+i)
                r = min(b, start+i+1)
                src = i % period
                v = h * (r-l)
                before_v[src] += v
                before[src] += rho*v
                for j in range(floor(l+shift-start), ceil(r+shift-start)):
                    v = h*(min(r+shift,start+j+1)-max(l+shift,start+j))
                    dst = j % period
                    after_v[dst] += v
                    after[dst] += rho*v
                    p[dst] += rho*v*velocity[src]
                    if j != i:
                        sign = 1 if j > i else -1
                        key = (max(i,j) % period, sign, count)
                        face[key] += rho*v
                        volume_flux[key] += v
        if expected != period:
            raise ValueError("incomplete interval partition")
    if before_v != after_v or any(v != 1 for v in after_v):
        raise ValueError("dual carrier volume does not close")
    if sum(before) != sum(after) or sum(p) != sum(m*u for m,u in zip(before,velocity)):
        raise ValueError("mass or impulse does not close")
    return before, after, p, dict(face), dict(volume_flux)
