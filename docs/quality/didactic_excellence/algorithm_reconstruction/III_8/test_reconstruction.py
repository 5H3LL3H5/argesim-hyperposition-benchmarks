"""Standalone unit tests for III_8 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII8OperatorPipeline(unittest.TestCase):
    """Verify hash leak check, complex parameter count, and resolution transfer."""

    def test_leakage_detection_and_complex_param_count(self) -> None:
        self.assertEqual(impl.count_parameters([1.0, 2.0 + 3.0j, [4.0 - 1.0j]]), 5)
        with self.assertRaises(ValueError):
            impl.parameter_holdout_split(
                [[1.0, 2.0], [1.0, 2.0]],
                [[0.0, 0.0], [0.0, 0.0]],
                [0, 1],
                val_keys={1},
                test_keys=set(),
            )

    def test_spectral_operator_training_and_resolution_transfer(self) -> None:
        # Target operator: periodic 1D heat diffusion u_t = 0.05 u_xx at T=1.0
        # Exact multiplier on mode k: exp(-0.05 * k^2)
        n_train = 16
        xs_train: list[list[float]] = []
        ys_train: list[list[float]] = []
        keys: list[int] = []
        grid = [2.0 * math.pi * j / n_train for j in range(n_train)]
        for idx in range(12):
            a1 = 0.5 + 0.1 * idx
            a2 = 0.3 * math.cos(idx)
            x_row = [a1 * math.sin(xg) + a2 * math.cos(2.0 * xg) for xg in grid]
            y_row = [
                a1 * math.exp(-0.05) * math.sin(xg)
                + a2 * math.exp(-0.20) * math.cos(2.0 * xg)
                for xg in grid
            ]
            xs_train.append(x_row)
            ys_train.append(y_row)
            keys.append(idx)

        splits = impl.parameter_holdout_split(
            xs_train, ys_train, keys, val_keys={8, 9}, test_keys={10, 11}
        )
        model, report = impl.train_spectral_operator_adam(splits, k_max=3, epochs=80, lr=0.05)
        self.assertLess(float(report["test_mse"]), 1e-4)

        # Resolution transfer to 32 grid points without retraining
        n_fine = 32
        grid_f = [2.0 * math.pi * j / n_fine for j in range(n_fine)]
        x_f = [1.1 * math.sin(xg) - 0.2 * math.cos(2.0 * xg) for xg in grid_f]
        y_f_ex = [
            1.1 * math.exp(-0.05) * math.sin(xg)
            - 0.2 * math.exp(-0.20) * math.cos(2.0 * xg)
            for xg in grid_f
        ]
        y_f_pred = model.forward(x_f)
        fine_mse = sum((a - b) ** 2 for a, b in zip(y_f_pred, y_f_ex)) / n_fine
        self.assertLess(fine_mse, 5e-4)


if __name__ == "__main__":
    unittest.main()
