"""High-precision reference for the cancellation panel in Figure I.3."""

import math
from decimal import Decimal, localcontext


def cancellation_errors(x: float) -> tuple[float, float]:
    """Relative binary64 errors of both formulas on the positive panel-B interval."""
    if not 0.0 < x <= 0.1:
        raise ValueError("the cancellation panel uses 0 < x <= 0.1")
    with localcontext() as ctx:
        ctx.prec = 80
        x2 = Decimal.from_float(x) ** 2
        term = x2 / 2
        reference = term
        k = 1
        # The terms decrease on this interval. The first omitted term
        # bounds the truncation error of the alternating series.
        cutoff = term * Decimal("1e-70")
        while True:
            term = -term * x2 / ((2 * k + 1) * (2 * k + 2))
            if abs(term) <= cutoff:
                break
            reference += term
            k += 1
        naive = Decimal.from_float(1.0 - math.cos(x))
        stable = Decimal.from_float(2.0 * math.sin(x / 2.0)**2)
        return (float(abs(naive - reference) / reference),
                float(abs(stable - reference) / reference))
