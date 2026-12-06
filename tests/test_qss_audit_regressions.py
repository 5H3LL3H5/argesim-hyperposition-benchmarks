"""TDD regression tests for confirmed v11.1 production QSS solver defects."""

from __future__ import annotations

import math
import unittest

from argesim_benchmarks import (
    InitialValueProblem,
    IntegrationError,
    cheqss1,
    cheqss2,
    cheqss3,
    eliqss1,
    eliqss2,
    eliqss3,
    liqss1,
    liqss2,
    liqss3,
    liqss_bdf,
    mliqss1,
    mliqss2,
    mliqss3,
    qss1,
    qss2,
    qss3,
    qss4,
)
from argesim_benchmarks.qss_pdes_calendar import (
    PartitionedCalendar,
    certified_interval,
)
from argesim_benchmarks.solvers.advanced_qss import (
    _boundary_time,
    _difference_coefficients,
    _generalised_segment_times,
)


class QssAuditRegressionTests(unittest.TestCase):
    """Regression suite covering defects S1, S2, S3, S4a, S4b, and S4c."""

    def test_s1_generalised_liqss_advances_on_fast_timescales(self) -> None:
        # Exact horizons are ~2e-16..1e-14: positive and representable from t=0.
        rate = 1.0e14
        t_end = 1.5e-14
        exact = math.exp(-rate * t_end)
        problem = InitialValueProblem(
            lambda _t, y: (-rate * y[0],),
            0.0,
            (1.0,),
            t_end,
            name="s1-fast-generalised-liqss",
            autonomous=True,
        )

        def jac(_t: float, _y: tuple[float, ...]) -> tuple[tuple[float]]:
            return ((-rate,),)

        for solver in (eliqss1, eliqss2, eliqss3, cheqss1, cheqss2, cheqss3):
            with self.subTest(solver=solver.__name__):
                result = solver(problem, 0.01, jacobian=jac)
                self.assertEqual(result.final_time, t_end)
                self.assertLess(abs(result.final_state[0] - exact), 0.015)

        # Also verify rate=1e12 where eliqss1/cheqss1 previously failed at t=0.
        p12 = InitialValueProblem(
            lambda _t, y: (-1.0e12 * y[0],),
            0.0,
            (1.0,),
            1.5e-12,
            name="s1-fast-1e12",
            autonomous=True,
        )

        def j12(_t: float, _y: tuple[float, ...]) -> tuple[tuple[float]]:
            return ((-1.0e12,),)

        for solver in (eliqss1, cheqss1):
            with self.subTest(solver=f"{solver.__name__}-1e12"):
                result = solver(p12, 0.01, jacobian=j12)
                self.assertEqual(result.final_time, 1.5e-12)
                self.assertLess(abs(result.final_state[0] - math.exp(-1.5)), 0.015)

    def test_s2_fast_decoupled_components_do_not_falsely_coalesce(self) -> None:
        p_solo = InitialValueProblem(
            lambda _t, y: (-2.0e12 * y[0],),
            0.0,
            (1.0,),
            2.0e-12,
            autonomous=True,
        )
        p_pair = InitialValueProblem(
            lambda _t, y: (-1.0e13 * y[0], -2.0e12 * y[1]),
            0.0,
            (1.0, 1.0),
            2.0e-12,
            autonomous=True,
        )

        def jac_solo(_t: float, _y: tuple[float, ...]) -> tuple[tuple[float]]:
            return ((-2.0e12,),)

        def jac_pair(
            _t: float, _y: tuple[float, ...]
        ) -> tuple[tuple[float, float], tuple[float, float]]:
            return ((-1.0e13, 0.0), (0.0, -2.0e12))

        explicit = (qss2, qss3, qss4)
        for solver in explicit:
            with self.subTest(solver=solver.__name__):
                rs = solver(p_solo, 0.05)
                rp = solver(p_pair, 0.05)
                self.assertGreater(rs.stats.accepted_steps, 0)
                self.assertLess(abs(rp.final_state[1] - rs.final_state[0]), 1.0e-7)

        implicit = (
            liqss1,
            liqss2,
            liqss3,
            mliqss1,
            mliqss2,
            mliqss3,
            eliqss1,
            eliqss2,
            eliqss3,
            cheqss1,
            cheqss2,
            cheqss3,
        )
        for solver in implicit:
            with self.subTest(solver=solver.__name__):
                rs = solver(p_solo, 0.05, jacobian=jac_solo)
                rp = solver(p_pair, 0.05, jacobian=jac_pair)
                self.assertGreater(rs.stats.accepted_steps, 0)
                self.assertLess(abs(rp.final_state[1] - rs.final_state[0]), 1.0e-7)

        p_bdf_solo = InitialValueProblem(
            lambda _t, y: (-2.0e12 * y[0], -y[1]),
            0.0,
            (1.0, 1.0),
            1.0e-12,
            autonomous=True,
        )
        p_bdf_pair = InitialValueProblem(
            lambda _t, y: (-1.0e13 * y[0], -2.0e12 * y[1], -y[2]),
            0.0,
            (1.0, 1.0, 1.0),
            1.0e-12,
            autonomous=True,
        )
        rb_s = liqss_bdf(
            p_bdf_solo,
            0.05,
            bdf_partition=(1,),
            jacobian=lambda _t, _y: ((-2.0e12, 0.0), (0.0, -1.0)),
            min_step=1.0e-18,
            initial_step=1.0e-13,
        )
        rb_p = liqss_bdf(
            p_bdf_pair,
            0.05,
            bdf_partition=(2,),
            jacobian=lambda _t, _y: (
                (-1.0e13, 0.0, 0.0),
                (0.0, -2.0e12, 0.0),
                (0.0, 0.0, -1.0),
            ),
            min_step=1.0e-18,
            initial_step=1.0e-13,
        )
        self.assertLess(abs(rb_p.final_state[1] - rb_s.final_state[0]), 1.0e-6)

    def test_s2_liqss2_distinct_polynomials_share_first_contact(self) -> None:
        problem = InitialValueProblem(
            lambda _t, y: (-y[0], -0.5 * y[1]),
            0.0,
            (2.0, 1.5),
            1.1,
            autonomous=True,
        )

        # The initial errors t**2 - t/2 and 3*t**2/16 - t/16 first reach
        # their respective bands (1/2, 1/8) on the positive side at t=1.
        # Increasing only the second band separates the hits by ~5.5e-13,
        # still within the default time gate but outside spatial roundoff.
        for offset in (0.0, 2.0**-43):
            with self.subTest(second_band_offset=offset):
                result = liqss2(
                    problem,
                    (0.5, 0.125 + offset),
                    jacobian=lambda _t, _y: ((-1.0, 0.0), (0.0, -0.5)),
                    derivative_step=0.0625,
                )
                event_times = result.times[1:-1]
                self.assertEqual(len(event_times), 1 if offset == 0.0 else 2)
                self.assertEqual(result.stats.accepted_steps, 2)
                self.assertAlmostEqual(event_times[0], 1.0, delta=1.0e-12)
                if offset:
                    delay = event_times[1] - event_times[0]
                    self.assertLess(1.0e-13, delay)
                    self.assertLess(delay, 1.0e-12)

    def test_s3_cheqss1_shape_time_matches_difference_coefficients_contract(self) -> None:
        dq = 0.01
        shape_che, hor_che = _generalised_segment_times("chebyshev", 1, -1.0, 100.0)
        shape_ext, hor_ext = _generalised_segment_times("extended", 1, -1.0, 100.0)
        self.assertAlmostEqual(hor_che, hor_ext, delta=1.0e-15)
        coeffs_che = _difference_coefficients("chebyshev", 1, dq, shape_che)
        coeffs_ext = _difference_coefficients("extended", 1, dq, shape_ext)
        self.assertAlmostEqual(coeffs_che[0], -dq, delta=1.0e-15)
        self.assertAlmostEqual(coeffs_che[1], coeffs_ext[1], delta=1.0e-12)
        end_val = coeffs_che[0] + coeffs_che[1] * hor_che
        self.assertAlmostEqual(end_val, dq, delta=1.0e-14)

    def test_s4a_boundary_rounding_never_freezes_non_due_quantizer(self) -> None:
        # Helper contract: already at or outside boundary triggers immediately (0.0).
        self.assertEqual(
            _boundary_time([1.0, 1.0, 1.0], [0.0, 0.0, 0.0], 1.0, 10.0, 1.0e-12),
            0.0,
        )
        self.assertEqual(
            _boundary_time(
                [1.0 + 1.0e-15, 1.0, 1.0], [0.0, 0.0, 0.0], 1.0, 10.0, 1.0e-12
            ),
            0.0,
        )

        # End-to-end with default simultaneous_tolerance=1e-12:
        # base=1e10 makes non-due y1 round to >= dQ when y0 fires 1e-9 earlier.
        base = 1.0e10
        p2 = InitialValueProblem(
            lambda _t, y: (y[2], y[3], 2.0 * (1.0 + 1.0e-9), 2.0, y[1] - base),
            0.0,
            (0.0, base, 0.0, 0.0, 0.0),
            10.0,
            autonomous=True,
        )
        exact2 = 10.0**3 / 3.0
        for solver in (qss2, liqss2):
            with self.subTest(solver=solver.__name__):
                r = solver(p2, (0.7, 0.7, 1.0e6, 1.0e6, 1.0e9))
                self.assertAlmostEqual(r.final_state[-1], exact2, delta=10.0)

        p3 = InitialValueProblem(
            lambda _t, y: (
                y[2],
                y[3],
                y[4],
                y[5],
                6.0 * (1.0 + 1.0e-9),
                6.0,
                y[1] - base,
            ),
            0.0,
            (0.0, base, 0.0, 0.0, 0.0, 0.0, 0.0),
            10.0,
            autonomous=True,
        )
        exact3 = 10.0**4 / 4.0
        for solver in (qss3, liqss3):
            with self.subTest(solver=solver.__name__):
                r = solver(p3, (1.0, 1.0, 1.0e6, 1.0e6, 1.0e6, 1.0e6, 1.0e9))
                self.assertAlmostEqual(r.final_state[-1], exact3, delta=25.0)

        p4 = InitialValueProblem(
            lambda _t, y: (
                y[2],
                y[3],
                y[4],
                y[5],
                y[6],
                y[7],
                24.0 * (1.0 + 1.0e-9),
                24.0,
                y[1] - base,
            ),
            0.0,
            (0.0, base, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
            10.0,
            autonomous=True,
        )
        exact4 = 10.0**5 / 5.0
        r4 = qss4(p4, (1.0, 1.0, 1.0e6, 1.0e6, 1.0e6, 1.0e6, 1.0e6, 1.0e6, 1.0e9))
        self.assertAlmostEqual(r4.final_state[-1], exact4, delta=50.0)

    def test_s4b_clock_stall_raises_explicit_error_before_max_events(self) -> None:
        # y0 decays until its first event at t1 >= 0.1, switching on y1' = 1e20*(1 - y1)
        # whose local step dt ~ 1e-21..1e-20 is below ulp(t1)/2 for all QSS orders.
        problem = InitialValueProblem(
            lambda _t, y: (
                -y[0],
                0.0 if y[0] > 0.85 else 1.0e20 * (1.0 - y[1]),
            ),
            0.0,
            (1.0, 0.0),
            2.0,
            autonomous=True,
        )

        def jac(
            _t: float, y: tuple[float, ...]
        ) -> tuple[tuple[float, float], tuple[float, float]]:
            return (
                (-1.0, 0.0),
                (0.0, 0.0 if y[0] > 0.85 else -1.0e20),
            )

        for solver in (qss1, qss2, qss3, qss4):
            with self.subTest(solver=solver.__name__):
                with self.assertRaisesRegex(IntegrationError, "cannot advance"):
                    solver(problem, (0.1, 0.1), max_events=50)

        for solver in (liqss1, eliqss1, cheqss1):
            with self.subTest(solver=solver.__name__):
                with self.assertRaisesRegex(IntegrationError, "cannot advance"):
                    solver(problem, (0.1, 0.1), jacobian=jac, max_events=50)

    def test_s4b_qss2_clock_stall_with_active_relative_quantum(self) -> None:
        stalled_samples: list[tuple[float, float]] = []

        def observe(
            previous_time: float,
            _previous_state: tuple[float, ...],
            time: float,
            state: tuple[float, ...],
        ) -> bool:
            if time == previous_time:
                stalled_samples.append((time, state[1]))
            return False

        # y1 stays at 0.5 until y0's first event switches its RHS on. Its
        # latched band is 0.5 * abs(0.5) = 0.25 > 0.1, so the first y1 update
        # projects to 0.75 at the same clock time. A repeated stall must raise.
        problem = InitialValueProblem(
            lambda _t, y: (
                -y[0],
                0.0 if y[0] > 0.85 else 1.0e20 * (1.0 - y[1]),
            ),
            0.0,
            (1.0, 0.5),
            2.0,
            autonomous=True,
            _stop_after_step=observe,
        )
        with self.assertRaisesRegex(IntegrationError, "cannot advance"):
            qss2(problem, (0.1, 0.1), relative_quantum=(0.0, 0.5), max_events=50)
        self.assertEqual(len(stalled_samples), 1)
        time, state = stalled_samples[0]
        self.assertGreater(time, 0.1)
        self.assertEqual(state, 0.75)

    def test_s4c_pdes_calendar_rejects_boolean_arguments(self) -> None:
        with self.assertRaises(TypeError):
            PartitionedCalendar([0], True)
        with self.assertRaises(TypeError):
            PartitionedCalendar([False], 1)
        cal = PartitionedCalendar([0], 1)
        with self.assertRaises(TypeError):
            cal.schedule([(False, (1.0, 0))])
        with self.assertRaises(TypeError):
            cal.schedule([(0, (True, 0))])
        with self.assertRaises(TypeError):
            cal.schedule([(0, (1.0, True))])
        with self.assertRaises(TypeError):
            certified_interval(True, (1,), 1)
        with self.assertRaises(TypeError):
            certified_interval(1, (True,), 1)
        with self.assertRaises(TypeError):
            certified_interval(1, (1,), True)
        with self.assertRaises(TypeError):
            certified_interval(1, (1,), 1, iterations=True)


if __name__ == "__main__":
    unittest.main()
