"""Independent arithmetic for the targeted II.2/II.3/III.5 teaching corrections."""
import math
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import pairwise

import numpy as np


def test_fsal_state_reset_changes_required_first_slope():
    # Same autonomous vector field, no mode or parameter change.
    def rhs(y):
        return -2 * y

    assert rhs(1) == -2
    assert rhs(3) == -6
    assert rhs(1) != rhs(3)


def test_radau_cubic_rhs_has_interior_error_but_exact_endpoint():
    c = np.array([(4 - math.sqrt(6)) / 10, (4 + math.sqrt(6)) / 10, 1.0])
    # Integrate the interpolated derivative, independently of a solver.
    derivative = np.polynomial.Polynomial.fit(c, c**3, 2).convert()
    integral = derivative.integ()
    def p(theta):
        return integral(theta) - integral(0)

    assert math.isclose(p(1), 1 / 4, abs_tol=1e-15)
    assert math.isclose((0.5**4 / 4) - p(0.5), 1 / 320, abs_tol=1e-15)
    assert Fraction(1, 320) / (Fraction(1, 2)**4 / 320) == 16


def test_radau_fixed_terminal_time_endpoint_order():
    with localcontext() as ctx:
        ctx.prec = 65
        errors = []
        for n in (10, 20, 40, 80):
            z = -Decimal(2) / n
            r = (1 + Decimal(2)/5*z + z*z/20) / (
                1 - Decimal(3)/5*z + Decimal(3)/20*z*z - z**3/60
            )
            errors.append(abs(r**n - (-Decimal(2)).exp()))
        ratios = [float(a/b) for a, b in pairwise(errors)]
        assert 31.4 < ratios[0] < ratios[1] < ratios[2] < 32
        assert math.isclose(float(errors[0]), 1.16455606e-8, rel_tol=1e-8)
        assert math.isclose(float(errors[1]), 3.69709732e-10, rel_tol=1e-8)
        assert math.isclose(float(errors[2]), 1.16489104e-11, rel_tol=1e-8)
    # Check the rational stability expression against the coupled tableau solve.
    q = math.sqrt(6)
    a = np.array([[(88-7*q)/360, (296-169*q)/1800, (-2+3*q)/225],
                  [(296+169*q)/1800, (88+7*q)/360, (-2-3*q)/225],
                  [(16-q)/36, (16+q)/36, 1/9]])
    for z in (-0.2, -0.1, -0.05):
        stages = np.linalg.solve(np.eye(3) - z*a, np.ones(3))
        direct = 1 + z * (a[-1] @ stages)
        rational = (1+2*z/5+z*z/20)/(1-3*z/5+3*z*z/20-z**3/60)
        assert math.isclose(direct, rational, abs_tol=2e-15)


def test_cylinder_probe_blind_mode_and_signed_force():
    theta = np.arange(64) * math.tau / 64
    for amplitude in (2, 4):
        for sign in (-1, 1):
            pressure = amplitude * (np.cos(theta) + sign*np.sin(theta))
            force = -0.05 * math.tau * np.mean(pressure*np.sin(theta))
            assert math.isclose(pressure[32]-pressure[0], -2*amplitude, abs_tol=1e-14)
            assert math.isclose(force, -sign*math.pi*0.05*amplitude, abs_tol=1e-14)
