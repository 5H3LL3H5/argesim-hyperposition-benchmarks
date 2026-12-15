import math
import unittest

from argesim_benchmarks import (
    InitialValueProblem,
    cheqss1,
    cheqss2,
    cheqss3,
    eliqss1,
    eliqss2,
    eliqss3,
    liqss1,
    liqss2,
    liqss3,
    mliqss1,
    mliqss2,
    mliqss3,
    qss3,
    qss4,
)
from argesim_benchmarks.runtime import normalise_solver_name, solve_ivp
from argesim_benchmarks.solvers._polynomial import first_positive_root
from argesim_benchmarks.solvers.advanced_qss import (
    _difference_coefficients,
    _first_positive_unbounded_root,
    _liqss_candidate,
)


class AdvancedQssTests(unittest.TestCase):
    @staticmethod
    def decay_problem(t_bound: float = 1.0) -> InitialValueProblem:
        return InitialValueProblem(
            lambda _time, state: (-state[0],),
            0.0,
            (1.0,),
            t_bound,
            name="advanced-qss-decay",
            autonomous=True,
        )

    def test_qss3_and_qss4_converge_with_smaller_quanta(self) -> None:
        exact = math.exp(-1.0)
        for solver in (qss3, qss4):
            with self.subTest(solver=solver.__name__):
                coarse = abs(solver(self.decay_problem(), 0.05).final_state[0] - exact)
                fine = abs(
                    solver(self.decay_problem(), 0.003125).final_state[0] - exact
                )
                self.assertLess(fine, coarse)
                self.assertLess(fine, 2.0e-4)

    def test_low_degree_root_isolator_detects_tangential_roots(self) -> None:
        # The dyadic coefficients represent (t-1/4)^2 (t-3/4) exactly.
        coeffs = (-3/64, 7/16, -5/4, 1.0)
        self.assertAlmostEqual(first_positive_root(
            coeffs, 1.0, time_tolerance=1e-13
        ), 0.25, places=12)
        # The intended decimal example retains its exact rational double
        # root when the same coefficients are supplied in integer units.
        self.assertAlmostEqual(first_positive_root(
            (-28, 320, -1100, 1000), 1.0, time_tolerance=1e-13
        ), 0.2, places=12)
        # Rounding these decimal coefficients removes the supposed double
        # root at 0.2. The represented cubic only crosses near 0.7.
        self.assertAlmostEqual(first_positive_root(
            (-0.028, 0.32, -1.1, 1.0), 1.0, time_tolerance=1e-13
        ), 0.7, places=12)

    def test_root_isolator_keeps_a_simple_root_before_a_close_double_root(self) -> None:
        first = 0.4
        repeated = 0.4001
        # (t - first) * (t - repeated)^2
        coefficients = (
            -first * repeated**2,
            repeated**2 + 2.0 * first * repeated,
            -(first + 2.0 * repeated),
            1.0,
        )
        root = first_positive_root(
            coefficients, 1.0, time_tolerance=1.0e-13
        )
        self.assertAlmostEqual(root, first, places=8)

    def test_liqss2_decides_on_the_original_message_and_rhs(self) -> None:
        # x=1, a=-1, q_old=(1,v), r=(v,-v). In exact arithmetic
        # q*=(1+v,0). Rounding u0=1+v can reverse the edge decision.
        for v in (0.2, 0.1, -0.2, -0.1):
            smaller = math.nextafter(abs(v), 0.0)
            larger = math.nextafter(abs(v), math.inf)
            for delta in (smaller, abs(v), larger):
                expected = (
                    [1.0 - math.copysign(delta, v), v]
                    if delta < abs(v) else [1.0 + v, 0.0]
                )
                candidate = _liqss_candidate(
                    0, [[1.0, v, -v / 2]], [[1.0, v]],
                    [[v, -v]], [[-1.0]], delta, 2,
                )
                self.assertEqual(candidate, expected, (v, delta))

    def test_liqss2_unrepresentable_input_difference_has_a_finite_solution(self) -> None:
        # u0=2*X overflows if rounded, but the equilibrium is exactly X.
        self.assertEqual(
            _liqss_candidate(
                0, [[1e308, 0.0, 0.0]], [[1e308, 0.0]],
                [[0.0, 0.0]], [[-2.0]], 1.0, 2,
            ),
            [1e308, 0.0],
        )

    def test_liqss2_lower_edge_matches_public_single_segment(self) -> None:
        problem = InitialValueProblem(
            lambda _t, z: (0.2 - (z[0] - 1.0),),
            0.0, (1.0,), 1.0, autonomous=True,
        )
        for method in (liqss2, mliqss2):
            out = method(
                problem, math.nextafter(0.2, 0.0),
                derivative_step=5 * 2.0**-20, max_events=8,
                jacobian=lambda _t, _x: ((-1.0,),),
            )
            # q(s)=0.8+0.2s, so x(s)=1+0.4s-0.1s**2 on this segment.
            self.assertEqual(out.times, (0.0, 1.0))
            self.assertAlmostEqual(out.final_state[0], 1.3, places=14)

    def test_liqss2_equilibrium_including_both_edges(self) -> None:
        # x' = -8 q + u0 + 8 s, q_old = 0. The left acceleration is
        # positive even for a negative equilibrium intercept.
        for intercept in (-0.125, -0.0625, 0.0, 0.0625, 0.125):
            force = 1.0 + 8.0 * intercept
            candidate = _liqss_candidate(
                0, [[0.0, force, 4.0]], [[0.0, 0.0]],
                [[force, 8.0]], [[-8.0]], 0.125, 2,
            )
            self.assertEqual(candidate, [intercept, 1.0], intercept)
        # The old polynomial can also have zero second derivative.
        self.assertEqual(
            _liqss_candidate(
                0, [[0.0, 0.5, 0.0]], [[0.0, 0.0]],
                [[0.5, 0.0]], [[-8.0]], 0.125, 2,
            ),
            [0.0625, 0.0],
        )

    def test_liqss2_outside_band_uses_predictor_and_preserves_left_slope(self) -> None:
        # D(z, 0) = 64(z - b). Just outside the closed band, choose
        # the edge by the common sign at both ends, even if d0 disagrees.
        for sign in (-1.0, 1.0):
            b = sign * (0.125 + 2.0**-40)
            force = 1.0 + 8.0 * b
            self.assertEqual(
                _liqss_candidate(
                    0, [[0.0, force, 4.0]], [[0.0, 0.0]],
                    [[force, 8.0]], [[-8.0]], 0.125, 2,
                ),
                [-sign * 0.125, force],
            )

    def test_liqss2_rounded_intercept_cannot_hide_a_strict_sign(self) -> None:
        # The exact intercept is 3/10, just larger than binary64 0.3.
        # Rounding before the comparison would select the opposite edge.
        for quantum, expected in (
            (0.3, [-0.3, 4.0]),
            (math.nextafter(0.3, math.inf), [0.3, 1.0]),
        ):
            self.assertEqual(
                _liqss_candidate(
                    0, [[0.0, 4.0, 5.0]], [[0.0, 0.0]],
                    [[4.0, 10.0]], [[-10.0]], quantum, 2,
                ),
                expected,
            )

    def test_liqss2_finite_decision_despite_intermediate_overflow(self) -> None:
        # An exterior equilibrium slope need not fit in binary64.
        self.assertEqual(
            _liqss_candidate(
                0, [[0.0, 0.0, 7.5e307]], [[0.0, 0.0]],
                [[0.0, 1.5e308]], [[-0.5]], 0.125, 2,
            ),
            [0.125, 0.0],
        )
        # The numerator can also overflow while both coefficients fit.
        self.assertEqual(
            _liqss_candidate(
                0, [[0.0, -1.42e308, 6.1e307]], [[0.0, 0.0]],
                [[-1.42e308, 1.22e308]], [[-2.0]], 1.2e308, 2,
            ),
            [-1.015e308, 6.1e307],
        )

    def test_liqss2_decay_stops_inside_one_quantum(self) -> None:
        problem = InitialValueProblem(
            lambda _t, x: (-1024.0 * x[0],),
            0.0, (0.0078125,), 1.0, autonomous=True,
        )
        for solver in (liqss2, mliqss2):
            result = solver(
                problem, 0.015625, jacobian=lambda _t, _x: ((-1024.0,),),
                derivative_step=2.0**-12, max_events=4,
            )
            self.assertEqual(result.times, (0.0, 1.0))
            self.assertEqual(result.final_state, problem.y0)
            exact = problem.y0[0] * math.exp(-1024.0)
            self.assertLess(abs(result.final_state[0] - exact), 0.015625)

    def test_liqss_orders_converge_on_a_stiff_triangular_system(self) -> None:
        problem = InitialValueProblem(
            lambda _time, state: (
                -1000.0 * state[0] + state[1],
                -state[1],
            ),
            0.0,
            (0.0, 1.0),
            1.0,
            name="stiff-triangular",
            autonomous=True,
        )
        jacobian = lambda _time, _state: ((-1000.0, 1.0), (0.0, -1.0))
        exact = ((math.exp(-1.0) - math.exp(-1000.0)) / 999.0, math.exp(-1.0))
        for solver in (liqss1, liqss2, liqss3):
            with self.subTest(solver=solver.__name__):
                result = solver(
                    problem,
                    (1.0e-5, 1.0e-3),
                    jacobian=jacobian,
                    max_events=10_000,
                )
                self.assertEqual(result.final_time, 1.0)
                error = max(
                    abs(actual - expected)
                    for actual, expected in zip(result.final_state, exact)
                )
                self.assertLess(
                    error,
                    6.0e-4,
                )

    def test_modified_liqss_suppresses_pairwise_oscillation(self) -> None:
        problem = InitialValueProblem(
            lambda _time, state: (
                -state[0] - state[1] + 0.2,
                state[0] - state[1] + 1.2,
            ),
            0.0,
            (-4.0, 4.0),
            20.0,
            name="mliqss-coupled-pair",
            autonomous=True,
        )
        jacobian = lambda _time, _state: ((-1.0, -1.0), (1.0, -1.0))
        for solver in (mliqss1, mliqss2, mliqss3):
            with self.subTest(solver=solver.__name__):
                result = solver(problem, 0.2, jacobian=jacobian)
                error = max(
                    abs(result.final_state[0] + 0.5),
                    abs(result.final_state[1] - 0.7),
                )
                self.assertLess(error, 0.01)
                self.assertLess(result.stats.accepted_steps, 50)

    def test_generalised_liqss_converges_on_a_stiff_triangular_system(self) -> None:
        problem = InitialValueProblem(
            lambda _time, state: (
                -1000.0 * state[0] + state[1],
                -state[1],
            ),
            0.0,
            (0.0, 1.0),
            1.0,
            name="generalised-liqss-stiff-triangular",
            autonomous=True,
        )
        jacobian = lambda _time, _state: ((-1000.0, 1.0), (0.0, -1.0))
        exact = ((math.exp(-1.0) - math.exp(-1000.0)) / 999.0, math.exp(-1.0))
        for solver in (
            eliqss1,
            eliqss2,
            eliqss3,
            cheqss1,
            cheqss2,
            cheqss3,
        ):
            with self.subTest(solver=solver.__name__):
                result = solver(
                    problem,
                    (1.0e-5, 1.0e-3),
                    jacobian=jacobian,
                    max_events=10_000,
                )
                error = max(
                    abs(actual - expected)
                    for actual, expected in zip(result.final_state, exact)
                )
                self.assertEqual(result.final_time, 1.0)
                self.assertLess(error, 3.0e-4)

    def test_extended_and_chebyshev_policies_reduce_scalar_event_counts(self) -> None:
        problem = InitialValueProblem(
            lambda _time, state: (1.0 - state[0],),
            0.0,
            (0.0,),
            5.0,
            name="published-generalised-liqss-scalar",
            autonomous=True,
        )
        jacobian = lambda _time, _state: ((-1.0,),)
        standard = [
            solver(problem, 1.0e-2, jacobian=jacobian)
            for solver in (liqss1, liqss2, liqss3)
        ]
        extended = [
            solver(problem, 1.0e-2, jacobian=jacobian)
            for solver in (eliqss1, eliqss2, eliqss3)
        ]
        chebyshev = [
            solver(problem, 1.0e-2, jacobian=jacobian)
            for solver in (cheqss1, cheqss2, cheqss3)
        ]

        self.assertEqual(extended[0].times, chebyshev[0].times)
        self.assertEqual(extended[0].states, chebyshev[0].states)
        for old, new in zip(standard, extended):
            self.assertLess(new.stats.accepted_steps, old.stats.accepted_steps)
        for old, new in zip(standard, chebyshev):
            self.assertLess(new.stats.accepted_steps, old.stats.accepted_steps)
        self.assertLess(
            chebyshev[1].stats.accepted_steps,
            extended[1].stats.accepted_steps,
        )
        self.assertLess(
            chebyshev[2].stats.accepted_steps,
            extended[2].stats.accepted_steps,
        )
        exact = 1.0 - math.exp(-5.0)
        for result in (*extended, *chebyshev):
            self.assertLess(abs(result.final_state[0] - exact), 1.1e-2)

    def test_chebyshev_difference_polynomials_are_uniformly_bounded(self) -> None:
        quantum = 0.25
        horizon = 0.7
        for order in (1, 2, 3):
            with self.subTest(order=order):
                polynomial = _difference_coefficients(
                    "chebyshev", order, quantum, horizon
                )
                errors = [
                    sum(
                        coefficient * (horizon * sample / 1000.0) ** power
                        for power, coefficient in enumerate(polynomial)
                    )
                    for sample in range(1001)
                ]
                self.assertLessEqual(max(map(abs, errors)), quantum + 1.0e-12)
                self.assertAlmostEqual(abs(errors[0]), quantum)
                self.assertAlmostEqual(abs(errors[-1]), quantum)

    def test_horizon_root_keeps_small_root_with_remote_second_root(self) -> None:
        # The second root is about -8e28; scaling the whole interval to that
        # root must not discard the physically relevant root at t=2.
        root = _first_positive_unbounded_root((-16.0, 8.0, 1.0e-28))
        self.assertAlmostEqual(root, 2.0)

    def test_jacobian_free_liqss_matches_exact_linear_jacobian(self) -> None:
        problem = self.decay_problem(0.25)
        numerical = liqss2(problem, 0.01)
        exact = liqss2(
            problem,
            0.01,
            jacobian=lambda _time, _state: ((-1.0,),),
        )
        self.assertAlmostEqual(numerical.final_state[0], exact.final_state[0])

    def test_dispatch_supports_full_family_and_inherits_qss_defaults(self) -> None:
        defaults = {"qss2": {"quantum": 1.0e-3}}
        methods = (
            "qss3",
            "qss4",
            "eliqss",
            "eliqss2",
            "eliqss3",
            "cheqss",
            "cheqss2",
            "cheqss3",
            "liqss",
            "liqss2",
            "liqss3",
            "mliqss",
            "mliqss2",
            "mliqss3",
        )
        for method in methods:
            with self.subTest(method=method):
                result = solve_ivp(
                    self.decay_problem(0.1), method, defaults=defaults
                )
                self.assertEqual(result.final_time, 0.1)
        self.assertEqual(normalise_solver_name("LIQSS"), "liqss1")
        self.assertEqual(normalise_solver_name("mLIQSS"), "mliqss1")
        self.assertEqual(normalise_solver_name("eLIQSS"), "eliqss1")
        self.assertEqual(normalise_solver_name("EQSS2"), "eliqss2")
        self.assertEqual(normalise_solver_name("CheQSS"), "cheqss1")

    def test_invalid_advanced_controls_are_rejected(self) -> None:
        with self.assertRaises(TypeError):
            qss3(self.decay_problem(), 0.1, derivative_step=True)
        with self.assertRaises(ValueError):
            liqss1(
                self.decay_problem(),
                0.1,
                jacobian=lambda _time, _state: ((-1.0, 0.0),),
            )
        with self.assertRaises(TypeError):
            mliqss1(self.decay_problem(), 0.1, coupling_tolerance=True)


if __name__ == "__main__":
    unittest.main()
