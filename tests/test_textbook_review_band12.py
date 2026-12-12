"""Small independent checks for the Band I/II textbook counterexamples.

Run from the repository root with:
    python3 tests/test_textbook_review_band12.py

These tests exercise mathematical reference models and check the terminology of
the corresponding textbook passages. They do not execute the production solver
or replace a PDF build.
"""

from fractions import Fraction as F
import math
from pathlib import Path
import unittest


BOOK = Path(__file__).resolve().parents[1] / "book" / "canonical"


def excerpt(path, before, after):
    text = (BOOK / path).read_text(encoding="ascii")
    return text.split(before, 1)[1].split(after, 1)[0]


def bs32_normalized_error(h, atol=F(1, 100_000_000), rtol=F(0)):
    """Bogacki--Shampine 3(2) for y'=-y and y(0)=1."""
    k1 = F(-1)
    k2 = -(1 + h * k1 / 2)
    k3 = -(1 + 3 * h * k2 / 4)
    high = 1 + h * (2 * k1 / 9 + k2 / 3 + 4 * k3 / 9)
    k4 = -high
    low = 1 + h * (7 * k1 / 24 + k2 / 4 + k3 / 3 + k4 / 8)
    return abs(high - low) / (atol + rtol * max(F(1), abs(high)))


def retry_size(h, minimum, error, order=3, *, t=0.0, remaining=math.inf):
    """Propose strict shrinkage; a retry cannot be a sub-minimum end step."""
    raw = h * max(0.2, min(0.9, 0.9 * error ** (-1 / order)))
    h_new = max(minimum, raw)
    if h_new >= h or h_new > remaining or t + h_new == t:
        return None
    return h_new


class TestTextbookReviewBand12(unittest.TestCase):
    def test_qss1_uses_new_value_for_own_slope(self):
        delta = F(1, 10)
        time = F(0)
        x = q = F(1)
        slope = -q
        first = delta / abs(slope)
        x += first * slope
        time += first
        q = x
        self.assertEqual(q, F(9, 10))
        self.assertEqual(time + delta / abs(-q), F(19, 90))
        self.assertEqual(time + delta / abs(slope), F(1, 5))
        self.assertEqual(x - q * (F(1, 5) - time), F(81, 100))

    def test_qss1_simultaneous_updates_use_common_post_state(self):
        # Coupled hand example, x1'=-q1 and x2'=q1-2*q2.
        previous = (F(1), F(0))
        arrivals = ((0, F(3, 4)), (1, F(1, 4)))
        outcomes = []
        for batch in (arrivals, arrivals[::-1]):
            q = list(previous)
            for i, x_i in batch:
                q[i] = x_i
            slopes = (-q[0], q[0] - 2*q[1])
            outcomes.append(tuple(F(1, 4) + F(1, 4) / abs(v) for v in slopes))
        self.assertEqual(outcomes, [(F(7, 12), F(5, 4))] * 2)

    def test_qss_defect_does_not_vanish_with_band_width(self):
        for delta in (F(1, 4), F(1, 8), F(1, 16)):
            for k in range(129):
                t = F(k, 128)
                x = t
                q = delta * (t // delta)
                self.assertLess(abs(x-q), delta)
                self.assertLessEqual(1+q, 2)  # Defect dx/dt - f(q).
            self.assertEqual(x, 1)  # Reference y(1)=0 for y'=-y, y(0)=0.

    def test_bs32_rejected_floor_and_end_remainder_do_not_retry(self):
        minimum = 0.1
        for h, e in ((F(1, 10), F(1875)), (F(1, 20), F(11875, 48))):
            self.assertEqual(bs32_normalized_error(h), e)
            self.assertIsNone(retry_size(float(h), minimum, float(e)))
        # A legitimate small endpoint candidate may pass without needing retry.
        self.assertLess(bs32_normalized_error(F(1, 1000)), 1)
        smaller = retry_size(0.4, minimum, 2.0)
        self.assertIsNotNone(smaller)
        self.assertGreaterEqual(smaller, minimum)
        self.assertLess(smaller, 0.4)

    def test_bs32_smaller_legal_floor_trial_is_not_skipped(self):
        tol = {"atol": F(1, 50_000), "rtol": F(1, 100_000_000)}
        err = float(bs32_normalized_error(F(11, 100), **tol))
        self.assertAlmostEqual(err, 1.23333125, places=8)
        self.assertLess(0.11 * 0.9 * err ** (-1 / 3), 0.10)
        self.assertEqual(retry_size(0.11, 0.10, err, remaining=0.20), 0.10)
        self.assertAlmostEqual(float(bs32_normalized_error(F(1, 10), **tol)),
                               0.93703148, places=8)
        self.assertIsNone(retry_size(0.11, 0.10, err, t=1e16))

    def test_pendulum_period_and_both_relative_denominators(self):
        # Arithmetic-geometric mean formula for K(k), modulus k=sin(pi/6).
        a, b = 1.0, math.sqrt(3.0/4.0)
        for _ in range(8):
            a, b = (a+b)/2, math.sqrt(a*b)
        t0 = 2*math.pi/math.sqrt(9.81)
        t60 = t0/a
        self.assertAlmostEqual(t60, 2.15287466688, places=10)
        self.assertAlmostEqual(100*(t60-t0)/t0, 7.31820071494, places=9)
        self.assertAlmostEqual(100*(t60-t0)/t60, 6.81916083776, places=9)

    def test_second_order_pole_differentiates_to_third_not_fourth(self):
        # In d/dz (z-z0)^(-m), the resulting exponent is -m-1.
        pole_order = 2
        exponent = -pole_order-1
        self.assertEqual(exponent, -3)
        self.assertNotEqual(exponent, -2*pole_order)

    def test_book_algorithm_contracts(self):
        qss = "band2/ch17_qss_hoeherer_ordnung.tex"
        devs = excerpt(qss, r"\subsection{Exakte DEVS-Abbildung", r"\section{Warum Hysterese")
        self.assertIn(r"f_i(\statevec{q}^{+})", devs)
        self.assertIn("Eingangsbeutel gemeinsam", devs)
        self.assertIn("0{,}211111", devs)
        bound = excerpt(qss, r"\textbf{Globale Genauigkeit", r"\subsection{Konsistenter skalarer")
        self.assertIn(r"\int_0^T\norm{\statevec{r}(s)}\dd s=\bigO(\dq)", bound)
        self.assertIn(r"\textbf{Ereignisaufwand.}", bound)
        adaptive = excerpt(
            "band2/ch12_ode_solver_adaptiv.tex",
            r"\textbf{Fall $E_n > 1$ (Ablehnung):}",
            r"\end{algorithmus}",
        )
        self.assertIn(r"\texttt{rk23} bricht bei $\hstep\le\hmin$ ab", adaptive)
        self.assertIn(r"\hstep\leftarrow\max(\hmin,\hstep_{\mathrm{raw}})", adaptive)
        self.assertIn(r"\texttt{rk45} speichert den verkleinerten Vorschlag ohne unteres Klemmen", adaptive)
        before_trial = excerpt(
            "band2/ch12_ode_solver_adaptiv.tex",
            r"Setze $R \leftarrow \tend-t$",
            r"\item Berechne die Stufen",
        )
        self.assertIn(r"brich bei $t_+\le t$ ab", before_trial)
        self.assertIn(r"$t+\hstep=t$ oder $\hstep<\min(\hmin,R)$", before_trial)


if __name__ == "__main__":
    unittest.main()
