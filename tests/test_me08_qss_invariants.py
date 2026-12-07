"""Independent invariant, negative-control, and contract tests for ME08 (QSS1-QSS3)."""

from __future__ import annotations

import json
import math
from pathlib import Path
import unittest

from labs._mini_experiments.me08_quantization_accuracy import run as me08_run
from tools.review_workflows.w06_laboratory_audit import verify_sha256sums_file

REPO_ROOT = Path(__file__).resolve().parents[1]
ME08_DIR = REPO_ROOT / "labs" / "_mini_experiments" / "me08_quantization_accuracy"
SWEEP_DQS = (0.01, 0.0025, 0.000625, 0.00015625)
EXPECTED_T3_EVENTS = {
    1: (95, 380, 1520, 6081),
    2: (11, 22, 44, 88),
    3: (5, 8, 12, 19),
}


def _eval_poly(coeffs: tuple[float, ...], tau: float) -> float:
    return math.fsum(c * (tau**idx) for idx, c in enumerate(coeffs))


def _historical_stale_qss_segments(
    order: int, dq: float, t_end: float
) -> list[tuple[float, float, tuple[float, ...], tuple[float, ...], bool]]:
    """Reproduce historical stale-derivative update bug for negative control tests."""
    x0 = 1.0
    q = [1.0, -1.0 if order >= 2 else 0.0, 1.0 if order >= 3 else 0.0]
    t = 0.0
    fact = 1 if order == 1 else (2 if order == 2 else 6)
    out: list[tuple[float, float, tuple[float, ...], tuple[float, ...], bool]] = []
    for _ in range(20000):
        if t >= t_end:
            break
        x1 = -q[0]
        x2 = -q[1]
        x3 = -q[2]
        highest = x1 if order == 1 else (x2 if order == 2 else x3)
        dt = (fact * dq / abs(highest)) ** (1.0 / order)
        is_event = dt < (t_end - t) and (t + dt) < t_end
        h = dt if is_event else (t_end - t)
        x_coeffs = (x0, x1, 0.5 * x2, x3 / 6.0)[: order + 1]
        q_coeffs = (q[0], q[1], 0.5 * q[2])[:order]
        out.append((t, h, x_coeffs, q_coeffs, is_event))
        x_next = _eval_poly(x_coeffs, h)
        x1_next = x1 + x2 * h + 0.5 * x3 * h**2
        x2_next = x2 + x3 * h
        t += h
        x0 = x_next
        if not is_event:
            break
        # Historical 3420472 bug: carried over old segment x derivatives instead of -a*q reset.
        q[0] = x0
        q[1] = x1_next if order >= 2 else 0.0
        q[2] = x2_next if order >= 3 else 0.0
    return out


class TestMe08QssInvariants(unittest.TestCase):
    """Independent oracle verification against actual ME08 segment trace output."""

    def test_all_orders_segment_trace_invariants_and_global_bound(self) -> None:
        self.assertTrue(
            hasattr(me08_run, "iter_qss_decay_segments"),
            "ME08 must expose actual segment trace interface iter_qss_decay_segments",
        )
        max_threshold_residual = 0.0
        for order in (1, 2, 3):
            observed_events: list[int] = []
            for dq in SWEEP_DQS:
                with self.subTest(order=order, dq=dq):
                    segments = list(me08_run.iter_qss_decay_segments(order, dq, t_end=3.0))
                    self.assertGreater(len(segments), 0)
                    t_cur = 0.0
                    x_cur = 1.0
                    internal_events = 0
                    for idx, seg in enumerate(segments):
                        self.assertAlmostEqual(seg.t_start, t_cur, delta=2e-13)
                        self.assertGreater(seg.duration, 0.0)
                        self.assertEqual(len(seg.x_coeffs), order + 1)
                        self.assertEqual(len(seg.q_coeffs), order)
                        # Continuity at segment entry
                        self.assertAlmostEqual(seg.x_coeffs[0], x_cur, delta=2e-13)
                        # Consistent scalar restart: lower-order cancellation + RHS x' = -a*q
                        for j in range(order):
                            self.assertAlmostEqual(seg.x_coeffs[j], seg.q_coeffs[j], delta=2e-14)
                            self.assertAlmostEqual(
                                (j + 1) * seg.x_coeffs[j + 1] + seg.q_coeffs[j],
                                0.0,
                                delta=2e-14,
                            )
                        # Quantization band & global analytical bound across interior and endpoints
                        for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
                            u = frac * seg.duration
                            x_u = _eval_poly(seg.x_coeffs, u)
                            q_u = _eval_poly(seg.q_coeffs, u)
                            t_u = seg.t_start + u
                            self.assertLessEqual(abs(x_u - q_u), dq + 2e-14)
                            bound = dq * (-math.expm1(-t_u))
                            self.assertLessEqual(
                                abs(x_u - math.exp(-t_u)),
                                bound + 2e-13,
                            )
                        x_end = _eval_poly(seg.x_coeffs, seg.duration)
                        q_end = _eval_poly(seg.q_coeffs, seg.duration)
                        self.assertAlmostEqual(seg.x_end, x_end, delta=2e-14)
                        self.assertAlmostEqual(seg.q_end, q_end, delta=2e-14)
                        t_cur = seg.t_start + seg.duration
                        x_cur = x_end
                        if seg.is_event:
                            self.assertFalse(seg.terminal_evaluation)
                            residual = abs(abs(x_end - q_end) - dq)
                            max_threshold_residual = max(max_threshold_residual, residual)
                            self.assertLess(residual, 2e-14)
                            self.assertLess(t_cur, 3.0)
                            internal_events += 1
                        else:
                            # Terminal evaluation must be the final segment and NOT counted as event
                            self.assertTrue(seg.terminal_evaluation)
                            self.assertEqual(idx, len(segments) - 1)
                    self.assertAlmostEqual(t_cur, 3.0, delta=2e-13)
                    observed_events.append(internal_events)
                    val, ev = me08_run.run_qss_decay(order, dq, t_end=3.0)
                    self.assertEqual(ev, internal_events)
                    self.assertAlmostEqual(val, x_cur, delta=2e-14)
            self.assertEqual(tuple(observed_events), EXPECTED_T3_EVENTS[order])
        self.assertLess(max_threshold_residual, 1e-14)

    def test_terminal_evaluation_is_separated_from_internal_events(self) -> None:
        # Horizon shorter than first QSS2 threshold sqrt(0.02) ~ 0.14142 => 0 internal events
        segments = list(me08_run.iter_qss_decay_segments(2, 0.01, t_end=0.1))
        self.assertEqual(len(segments), 1)
        self.assertFalse(segments[0].is_event)
        self.assertTrue(segments[0].terminal_evaluation)
        x_end, events = me08_run.run_qss_decay(2, 0.01, t_end=0.1)
        self.assertEqual(events, 0)
        self.assertAlmostEqual(x_end, 1.0 - 0.1 + 0.005, delta=1e-15)

        # Zero initial state x_init=0 => stationary solution, 0 internal events
        x_zero, ev_zero = me08_run.run_qss_decay(3, 0.01, t_end=2.0, x_init=0.0)
        self.assertEqual(ev_zero, 0)
        self.assertEqual(x_zero, 0.0)

        # Zero horizon t_end=0 => 0 segments, 0 events, returns x_init
        segs_zero_t = list(me08_run.iter_qss_decay_segments(2, 0.01, t_end=0.0))
        self.assertEqual(segs_zero_t, [])
        x_t0, ev_t0 = me08_run.run_qss_decay(2, 0.01, t_end=0.0)
        self.assertEqual(ev_t0, 0)
        self.assertEqual(x_t0, 1.0)

    def test_negative_controls_historical_qss2_and_qss3_bugs_violate_invariants(self) -> None:
        # Historical QSS2 second event at dQ = 0.01 misses threshold: |r| = 0.008473752530138112
        dq = 0.01
        stale_qss2 = _historical_stale_qss_segments(2, dq, 1.0)
        _, h2_old, c2_old, q2_old, ev2_old = stale_qss2[1]
        self.assertTrue(ev2_old)
        old_mismatch = abs(_eval_poly(c2_old, h2_old) - _eval_poly(q2_old, h2_old))
        self.assertAlmostEqual(old_mismatch, 0.008473752530138112, delta=1e-14)
        self.assertGreater(abs(old_mismatch - dq), 1.5e-3)

        # Current ME08 QSS2 second event hits exact threshold dQ = 0.01
        fixed_qss2 = list(me08_run.iter_qss_decay_segments(2, dq, t_end=1.0))
        seg2 = fixed_qss2[1]
        self.assertTrue(seg2.is_event)
        self.assertLess(abs(abs(seg2.x_end - seg2.q_end) - dq), 1e-14)

        # Historical QSS3 at dQ = 0.01 violates quantization band (~1.37052668 * dQ)
        stale_qss3 = _historical_stale_qss_segments(3, dq, 3.0)
        max_ratio_old = 0.0
        for _, h, c, q, _ in stale_qss3:
            for k in range(21):
                u = (k / 20.0) * h
                max_ratio_old = max(max_ratio_old, abs(_eval_poly(c, u) - _eval_poly(q, u)) / dq)
        self.assertGreater(max_ratio_old, 1.35)

        # Current ME08 QSS3 at dQ = 0.0025 matches corrected ~6.120e-4 (not spurious old ~1.42e-5)
        x3_fixed, ev3_fixed = me08_run.run_qss_decay(3, 0.0025, t_end=3.0)
        self.assertEqual(ev3_fixed, 8)
        err_fixed = abs(x3_fixed - math.exp(-3.0))
        self.assertAlmostEqual(err_fixed, 6.1201e-4, delta=5e-6)
        self.assertGreater(err_fixed, 1e-4)

    def test_explicit_failure_on_budget_exhaustion_invalid_params_and_stalled_time(self) -> None:
        # Exhausted event budget must fail explicitly (never silently return a partial state)
        with self.assertRaises(RuntimeError):
            me08_run.run_qss_decay(1, 0.01, t_end=3.0, max_events=1)
        with self.assertRaises(RuntimeError):
            list(me08_run.iter_qss_decay_segments(2, 0.01, t_end=3.0, max_events=5))

        # Invalid parameters must raise ValueError
        for bad_kwargs in (
            {"order": 0, "dq": 0.01, "t_end": 1.0},
            {"order": 4, "dq": 0.01, "t_end": 1.0},
            {"order": 1, "dq": 0.0, "t_end": 1.0},
            {"order": 1, "dq": -0.01, "t_end": 1.0},
            {"order": 1, "dq": math.nan, "t_end": 1.0},
            {"order": 1, "dq": math.inf, "t_end": 1.0},
            {"order": 1, "dq": 0.01, "t_end": -1.0},
            {"order": 1, "dq": 0.01, "t_end": math.inf},
            {"order": 1, "dq": 0.01, "t_end": 1.0, "rate": 0.0},
            {"order": 1, "dq": 0.01, "t_end": 1.0, "max_events": -1},
        ):
            with self.subTest(bad_kwargs=bad_kwargs):
                with self.assertRaises(ValueError):
                    me08_run.run_qss_decay(**bad_kwargs)

        # Stalled time progress (dt underflows to 0.0 or t + dt <= t) must raise ArithmeticError
        with self.assertRaises(ArithmeticError):
            me08_run.run_qss_decay(1, 1e-30, t_end=1.0, rate=1e300, x_init=1.0, max_events=5)
        with self.assertRaises(ArithmeticError):
            list(
                me08_run.iter_qss_decay_segments(
                    1, 1e-20, t_end=2.0, t_start=1.0, rate=1.0, x_init=1.0, max_events=5
                )
            )

    def test_exact_double_integrator_chain_has_zero_internal_events(self) -> None:
        s_end, x_end, internal_events = me08_run.run_qss3_double_integrator(t_end=1.0, dq=0.05)
        self.assertEqual(internal_events, 0)
        self.assertAlmostEqual(s_end, 1.0, delta=1e-15)
        self.assertAlmostEqual(x_end, 0.5, delta=1e-15)

        s2, x2, ev2 = me08_run.run_qss3_double_integrator(t_end=2.5, dq=0.01)
        self.assertEqual(ev2, 0)
        self.assertAlmostEqual(s2, 2.5, delta=1e-15)
        self.assertAlmostEqual(x2, 3.125, delta=1e-15)

        with self.assertRaises(ValueError):
            me08_run.run_qss3_double_integrator(t_end=-0.5, dq=0.05)
        with self.assertRaises(ValueError):
            me08_run.run_qss3_double_integrator(t_end=1.0, dq=0.0)

    def test_readme_contract_and_sha256sums_aligned_and_pure_ascii(self) -> None:
        sha_res = verify_sha256sums_file(ME08_DIR, ME08_DIR / "SHA256SUMS")
        self.assertTrue(sha_res["ok"], sha_res)

        for name in ("README.md", "contract.json", "run.py", "SHA256SUMS"):
            raw = (ME08_DIR / name).read_bytes()
            raw.decode("ascii")  # pure 7-bit ASCII

        contract = json.loads((ME08_DIR / "contract.json").read_text(encoding="ascii"))
        readme = (ME08_DIR / "README.md").read_text(encoding="ascii")

        # Must document actual T=3, 64x sweep dQ={0.01, 0.0025, 0.000625, 0.00015625} & T=1 QSS1 checks
        for text in (json.dumps(contract), readme):
            self.assertIn("0.00015625", text)
            self.assertIn("0.000625", text)
            self.assertIn("64", text)
            self.assertIn("T = 3", text)
            self.assertIn("0.04", text)
            self.assertIn("0.02", text)
            self.assertIn("0 interne", text)


if __name__ == "__main__":
    unittest.main()
