"""Tests for SciML Neural Operators, leakage guards, UQ calibration, and hybrid fallback."""

from __future__ import annotations

import importlib.util
import unittest

NUMPY_AVAILABLE = importlib.util.find_spec("numpy") is not None
TORCH_AVAILABLE = NUMPY_AVAILABLE and importlib.util.find_spec("torch") is not None
NEURALOP_AVAILABLE = TORCH_AVAILABLE and importlib.util.find_spec("neuralop") is not None


@unittest.skipUnless(NUMPY_AVAILABLE, "requires NumPy")
class SciMLDiagnosticsTests(unittest.TestCase):
    def test_leakage_guards_reject_overlapping_splits(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.sciml.diagnostics import (
            ChronologicalGroupSplit,
            ParameterHoldoutSplit,
            assert_disjoint_splits,
        )

        with self.assertRaises(ValueError):
            assert_disjoint_splits([0, 1, 2], [2, 3], [4, 5])

        chrono = ChronologicalGroupSplit(train_frac=0.5, val_frac=0.25, embargo=1)
        tr, va, te = chrono.split(20)
        self.assertLess(int(np.max(tr)), int(np.min(va)))
        self.assertLess(int(np.max(va)), int(np.min(te)))
        # Temporal inversion must raise
        with self.assertRaises(ValueError):
            chrono.validate(te, va, tr, timestamps=np.arange(20, dtype=np.float64))

        # Duplicate sample rows across splits must raise
        x_dup = np.vstack((np.ones((6, 4)), np.ones((6, 4))))
        keys = list(range(12))
        ph = ParameterHoldoutSplit(train_frac=0.5, val_frac=0.25, seed=11)
        with self.assertRaises(ValueError):
            ph.split(keys, inputs=x_dup)

        # Unique samples succeed
        x_uniq = np.arange(48, dtype=np.float64).reshape(12, 4)
        tr_k, va_k, te_k = ph.split(keys, inputs=x_uniq)
        ph.validate(keys, tr_k, va_k, te_k, inputs=x_uniq)

    def test_rollout_tracker_and_compute_budget(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.sciml.diagnostics import (
            ComputeBudgetRecord,
            evaluate_rollout,
        )

        ref = np.ones((2, 6, 8), dtype=np.float64)
        pred = ref.copy()
        for t in range(6):
            pred[:, t] += 0.1 * (2**t)
        rep = evaluate_rollout(pred, ref, blowup_threshold=0.5)
        self.assertTrue(rep.blew_up)
        self.assertIsNotNone(rep.blowup_step)
        self.assertGreater(rep.error_growth_ratio, 10.0)

        budget = ComputeBudgetRecord(
            model_name="FNO2d",
            real_parameters=5000,
            train_flops_est=1e8,
            train_wall_s=10.0,
            data_gen_wall_s=5.0,
            inference_wall_s_per_query=0.001,
            classical_wall_s_per_query=0.006,
        )
        self.assertAlmostEqual(budget.breakeven_queries, 3000.0, places=3)

    def test_four_way_split_excludes_conformal_cal_from_selection(self) -> None:
        import numpy as np

        from argesim_benchmarks.experiments.sciml_operator_study import (
            split_train_select_cal_test,
        )

        x = np.arange(120 * 8, dtype=np.float32).reshape(120, 2, 2, 2)
        keys = list(range(120))
        tr, sel, cal, te = split_train_select_cal_test(keys, x, seed=2027)
        sets = [set(tr.tolist()), set(sel.tolist()), set(cal.tolist()), set(te.tolist())]
        self.assertTrue(all(len(s) > 0 for s in sets))
        for i in range(4):
            for j in range(i + 1, 4):
                self.assertEqual(sets[i] & sets[j], set())

        # The binary64 product 0.55*110 is just above the exact tie 60.5.
        keys = list(range(110)) * 2
        rows = np.arange(440, dtype=np.float64).reshape(220, 2)
        parts = split_train_select_cal_test(keys, rows, seed=2027)
        groups = [{keys[i] for i in indices} for indices in parts]
        self.assertEqual([len(g) for g in groups], [61, 15, 16, 18])
        self.assertEqual(groups[0], set(np.random.default_rng(2027).permutation(110)[:61]))
        self.assertIn(59, groups[0])
        for indices, ids in zip(parts, groups, strict=True):
            self.assertEqual(set(indices), ids | {i + 110 for i in ids})


    def test_four_way_split_rejects_exact_duplicate_trajectory_input(self) -> None:
        import numpy as np

        from argesim_benchmarks.experiments.sciml_operator_study import (
            split_train_select_cal_test,
        )

        x = np.arange(20 * 8, dtype=np.float32).reshape(20, 2, 2, 2)
        for copied_id in (2, 20):
            with self.subTest(copied_id=copied_id):
                with self.assertRaisesRegex(ValueError, "duplicate input samples"):
                    split_train_select_cal_test(
                        [*range(20), copied_id], np.concatenate((x, x[2:3])), seed=2027
                    )

    def test_four_way_split_keeps_different_steps_of_each_trajectory_together(self) -> None:
        import numpy as np

        from argesim_benchmarks.experiments.sciml_operator_study import (
            split_train_select_cal_test,
        )

        x = np.arange(40 * 8, dtype=np.float32).reshape(40, 2, 2, 2)
        keys = list(range(20)) * 2
        splits = split_train_select_cal_test(keys, x, seed=2027)
        assignments = {idx: split for split, indices in enumerate(splits) for idx in indices}
        self.assertEqual(set(assignments), set(range(40)))
        self.assertTrue(all(len(indices) for indices in splits))
        for trajectory in range(20):
            self.assertEqual(assignments[trajectory], assignments[trajectory + 20])

    def test_negative_study_c18_uses_synthetic_5_hz_pair(self) -> None:
        from argesim_benchmarks.experiments.sciml_operator_study import (
            _load_c18_negative_study_data,
        )
        from argesim_benchmarks.models.c18_nonlinear_identification import (
            C18_SYNTHETIC_CSV_SHA256,
            c18_synthetic_data,
        )

        selected = _load_c18_negative_study_data()
        full = c18_synthetic_data(sampling_hz=100)
        for role, low, high in zip(("training", "validation"), selected, full, strict=True):
            with self.subTest(role=role):
                self.assertEqual(low.kind, "synthetic")
                self.assertEqual(low.source_sha256, C18_SYNTHETIC_CSV_SHA256)
                self.assertIn(f"C18-SYNTHETIC-v1; {role}; 5 Hz from 100 Hz source grid",
                              low.provenance)
                self.assertEqual(low.sampling_hz, 5.0)
                self.assertEqual(len(low.force), 100)
                self.assertEqual(low.thickening, high.thickening[::20])
                self.assertEqual(low.force, high.force[::20])
        self.assertNotEqual(selected[0].thickening, selected[1].thickening)
        self.assertNotEqual(selected[0].force, selected[1].force)


@unittest.skipUnless(TORCH_AVAILABLE, "requires PyTorch")
class SciMLOperatorTests(unittest.TestCase):
    def test_pipeline_rejects_zero_epochs_before_building_an_operator(self) -> None:
        from unittest.mock import patch

        import numpy as np

        from argesim_benchmarks.experiments import sciml_operator_study as study

        sample = np.zeros((1, 2, 2, 2), dtype=np.float32)
        with patch.object(study, "build_operator") as build:
            with self.assertRaisesRegex(ValueError, "epochs must be positive"):
                study._train_torch_operator("FNO2d", sample, sample, sample, sample,
                                            seed=2027, epochs=0)
        build.assert_not_called()

    def test_pipeline_rejects_entirely_invalid_validation_losses(self) -> None:
        from unittest.mock import Mock, patch

        import numpy as np

        from argesim_benchmarks.experiments import sciml_operator_study as study

        sample = np.zeros((1, 2, 2, 2), dtype=np.float32)
        model = Mock()
        losses = [
            loss for value in (np.nan, np.inf, -np.inf)
            for loss in (Mock(), Mock(**{"item.return_value": value}))
        ]
        with (
            patch.object(study, "build_operator", return_value=model),
            patch.object(study.torch.optim, "Adam"),
            patch.object(study.F, "mse_loss", side_effect=losses),
        ):
            with self.assertRaisesRegex(RuntimeError, "no valid checkpoint"):
                study._train_torch_operator("FNO2d", sample, sample, sample, sample,
                                            seed=2027, epochs=3)
        model.state_dict.assert_not_called()
        model.load_state_dict.assert_not_called()

    def test_all_operator_families_shapes_and_resolution_transfer(self) -> None:
        import torch

        from argesim_benchmarks.solvers.sciml.operators import (
            build_operator,
            count_parameters,
        )

        torch.manual_seed(42)
        x1d = torch.randn(2, 1, 32)
        fno1d = build_operator("FNO1d", in_channels=1, out_channels=1, hidden_channels=8, modes=8)
        self.assertEqual(fno1d(x1d).shape, (2, 1, 32))
        self.assertEqual(fno1d(torch.randn(2, 1, 64)).shape, (2, 1, 64))

        x2d_13 = torch.randn(2, 2, 13, 13)
        x2d_25 = torch.randn(2, 2, 25, 25)
        grid_models = {}
        for fam in (
            "FNO2d",
            "TFNO2d",
            "SFNO2d",
            "UNO2d",
            "UQNO2d",
            "LocalNO2d",
            "ModalPhysicsOperator",
        ):
            m = build_operator(fam)
            grid_models[fam] = m
            self.assertEqual(m(x2d_13).shape, (2, 2, 13, 13))
            self.assertEqual(m(x2d_25).shape, (2, 2, 25, 25))

        codano = build_operator("CoDANO2d", n_variables=2, codim=6, modes=(6, 6))
        self.assertEqual(codano(x2d_13).shape, (2, 2, 13, 13))
        self.assertEqual(codano(x2d_25).shape, (2, 2, 25, 25))

        # TFNO parameter compression vs FNO at equal width/modes
        self.assertLess(
            count_parameters(grid_models["TFNO2d"]),
            count_parameters(grid_models["FNO2d"]),
        )

        # Point-cloud / geometry operators (FNOGNO, GINO)
        src_pts = torch.rand(2, 30, 2)
        src_feat = torch.randn(2, 30, 2)
        qry_pts = torch.rand(2, 19, 2)
        for fam in ("FNOGNO", "GINO"):
            gm = build_operator(fam, in_channels=2, out_channels=2, hidden_channels=8)
            self.assertEqual(gm(src_pts, src_feat, qry_pts).shape, (2, 19, 2))
            self.assertEqual(gm(src_pts, src_feat).shape, (2, 30, 2))

    def test_sfno_prototype_cross_channel_shape(self) -> None:
        """Verify cross-channel and resolution-polymorphic forward shapes for prototype SFNO."""
        import torch

        from argesim_benchmarks.solvers.sciml.operators import (
            SFNO2d,
            SphericalHarmonicConv2d,
        )

        torch.manual_seed(7)
        conv = SphericalHarmonicConv2d(in_channels=3, out_channels=5, l_max=6, m_max=6)
        self.assertEqual(conv(torch.randn(2, 3, 13, 13)).shape, (2, 5, 13, 13))
        self.assertEqual(conv(torch.randn(2, 3, 21, 21)).shape, (2, 5, 21, 21))

        sfno = SFNO2d(in_channels=3, out_channels=5, hidden_channels=8, modes=(6, 6))
        self.assertEqual(sfno(torch.randn(2, 3, 13, 13)).shape, (2, 5, 13, 13))
        self.assertEqual(sfno(torch.randn(2, 3, 21, 21)).shape, (2, 5, 21, 21))

    def test_sfno_prototype_quadrature_non_orthogonality_and_truncation(self) -> None:
        """Verify interior-node trapezoidal weights, non-orthogonality, truncation, and non-equivariance."""
        import math
        import numpy as np
        import torch

        from argesim_benchmarks.solvers.sciml.operators import SphericalHarmonicConv2d

        # Exact float64 verification of the H=4 interior-node composite trapezoidal rule
        n_lat, l_eff = 4, 4
        theta = np.linspace(0.0, np.pi, n_lat + 2)[1:-1]
        cos_t = np.cos(theta)
        w_quad = np.sin(theta) * (np.pi / (n_lat + 1))
        sphere_area = float(2.0 * np.pi * np.sum(w_quad))
        self.assertLess(abs(sphere_area - 12.150207593466057), 1e-12)

        polys = np.zeros((l_eff, n_lat), dtype=np.float64)
        polys[0] = 1.0
        polys[1] = cos_t
        for ell in range(1, l_eff - 1):
            polys[ell + 1] = (
                (2 * ell + 1) * cos_t * polys[ell] - ell * polys[ell - 1]
            ) / (ell + 1)
        norms = np.sqrt(np.maximum(np.sum((polys**2) * w_quad[None, :], axis=1), 1e-12))
        polys_norm = polys / norms[:, None]
        gram_f64 = (polys_norm * w_quad[None, :]) @ polys_norm.T
        self.assertLess(abs(float(gram_f64[0, 2]) - (-0.08917048276608514)), 1e-12)

        # Live float32 basis cache check against analytical expectations
        torch.manual_seed(7)
        conv = SphericalHarmonicConv2d(in_channels=1, out_channels=1, l_max=4, m_max=4)
        fwd, inv = conv._legendre_basis(n_lat=4, l_eff=4, device=torch.device("cpu"))
        gram_f32 = (fwd @ inv).numpy()
        w_f32 = (fwd[0] / inv[:, 0]).numpy()
        self.assertLess(abs(2.0 * math.pi * float(w_f32.sum()) - 12.150207593466057), 1e-5)
        self.assertLess(abs(float(gram_f32[0, 2]) - (-0.08917048276608514)), 1e-6)

        # Modal truncation: pure longitudinal harmonic m=4 > m_eff=2 is annihilated
        conv_tr = SphericalHarmonicConv2d(in_channels=1, out_channels=1, l_max=2, m_max=2)
        phi = torch.linspace(0.0, 2.0 * math.pi, 17)[:-1]
        x_hi = torch.cos(4.0 * phi).view(1, 1, 1, 16).expand(1, 1, 8, 16).clone()
        with torch.inference_mode():
            self.assertLess(float(conv_tr(x_hi).abs().max()), 1e-5)

            # Prototype lacks full S^2 rotational equivariance (demonstrated via grid transpose)
            theta_8 = torch.linspace(0.0, math.pi, 10)[1:-1]
            phi_8 = torch.linspace(0.0, 2.0 * math.pi, 9)[:-1]
            x_y11 = torch.sin(theta_8).view(1, 1, 8, 1) * torch.cos(phi_8).view(1, 1, 1, 8)
            y_orig = conv(x_y11)
            y_trans = conv(x_y11.transpose(-2, -1)).transpose(-2, -1)
            self.assertGreater(float((y_orig - y_trans).abs().max()), 1e-2)

    def test_uqno_conformal_calibration_coverage(self) -> None:
        import numpy as np
        import torch

        from argesim_benchmarks.solvers.sciml.operators import (
            ConformalUQCalibrator,
            UQNO2d,
        )

        torch.manual_seed(17)
        model = UQNO2d(in_channels=2, out_channels=2, hidden_channels=8, modes=(4, 4), n_layers=2)
        x_cal = torch.randn(40, 2, 13, 13)
        y_cal = 0.3 * x_cal + 0.05 * torch.randn_like(x_cal)
        x_te = torch.randn(40, 2, 13, 13)
        y_te = 0.3 * x_te + 0.05 * torch.randn_like(x_te)

        with torch.inference_mode():
            mu_cal, sig_cal = model.forward_with_uncertainty(x_cal)
            cal = ConformalUQCalibrator(alpha=0.10, mode="sample_max")
            q_hat = cal.fit(mu_cal, sig_cal, y_cal)
            self.assertGreater(q_hat, 0.0)
            mu_te, sig_te = model.forward_with_uncertainty(x_te)
            lo, hi = cal.intervals(mu_te, sig_te)
            cov = float(np.mean((y_te.numpy() >= lo) & (y_te.numpy() <= hi)))
            field_cov = float(
                np.mean(np.all((y_te.numpy() >= lo) & (y_te.numpy() <= hi), axis=(1, 2, 3)))
            )
            cal_px = ConformalUQCalibrator(alpha=0.10, mode="pixel_wise")
            q_px = cal_px.fit(mu_cal, sig_cal, y_cal)
            self.assertGreater(q_px, 0.0)
            lo_px, hi_px = cal_px.intervals(mu_te, sig_te)
            cov_px = float(np.mean((y_te.numpy() >= lo_px) & (y_te.numpy() <= hi_px)))
        self.assertGreaterEqual(cov, 0.80)
        self.assertGreaterEqual(field_cov, 0.75)
        self.assertGreaterEqual(cov_px, 0.75)

        # Insufficient calibration set (N_cal + 1) * (1 - alpha) > N_cal must reject
        cal_small = ConformalUQCalibrator(alpha=0.10, mode="sample_max")
        with self.assertRaises(ValueError):
            cal_small.fit(mu_cal[:5], sig_cal[:5], y_cal[:5])
        inf_q = cal_small.fit(
            mu_cal[:5], sig_cal[:5], y_cal[:5], allow_insufficient=True
        )
        self.assertEqual(inf_q, float("inf"))

    def test_conformal_fit_is_transactional_and_requires_finite_inputs(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.sciml.operators import ConformalUQCalibrator

        targets = np.arange(1, 20, dtype=float)[:, None]
        mean, scale = np.zeros_like(targets), np.ones_like(targets)
        for mode in ("sample_max", "pixel_wise"):
            with self.subTest(mode=mode):
                cal = ConformalUQCalibrator(alpha=0.1, mode=mode)
                with self.assertRaisesRegex(ValueError, "fit"):
                    cal.intervals(mean, scale)
                self.assertEqual(cal.fit(mean, scale, targets), 18.0)
                with self.assertRaisesRegex(ValueError, "insufficient"):
                    cal.fit(mean[:2], scale[:2], targets[:2])
                for index in range(3):
                    for nonfinite in (np.nan, np.inf, -np.inf):
                        args = [array.copy() for array in (mean, scale, targets)]
                        args[index][-2:] = nonfinite
                        with self.assertRaisesRegex(ValueError, "finite"):
                            cal.fit(*args)
                self.assertEqual(cal.n_cal, 19)
                np.testing.assert_array_equal(cal.quantile, 18.0)
                lo, hi = cal.intervals(mean[:2], scale[:2])
                np.testing.assert_array_equal(lo, [[-18.0], [-18.0]])
                np.testing.assert_array_equal(hi, [[18.0], [18.0]])

                self.assertEqual(
                    cal.fit(mean[:2], scale[:2], targets[:2], allow_insufficient=True),
                    np.inf,
                )
                self.assertEqual(cal.n_cal, 2)
                lo, hi = cal.intervals(mean, scale)
                self.assertTrue(np.all(np.isneginf(lo)))
                self.assertTrue(np.all(np.isposinf(hi)))

    def test_conformal_intervals_reject_bad_shapes_and_nonfinite_predictions(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.sciml.operators import ConformalUQCalibrator

        mean, scale = np.zeros((19, 2)), np.ones((19, 2))
        for mode in ("sample_max", "pixel_wise"):
            with self.subTest(mode=mode):
                cal = ConformalUQCalibrator(mode=mode)
                cal.fit(mean, scale, scale)
                with self.assertRaisesRegex(ValueError, "shape"):
                    cal.intervals(mean, scale[:, :1])
                if mode == "pixel_wise":
                    with self.assertRaisesRegex(ValueError, "shape"):
                        cal.intervals(mean[:, :1], scale[:, :1])
                for index in range(2):
                    for nonfinite in (np.nan, np.inf, -np.inf):
                        args = [mean.copy(), scale.copy()]
                        args[index][0, 0] = nonfinite
                        with self.assertRaisesRegex(ValueError, "finite"):
                            cal.intervals(*args)

    def test_conformal_intervals_promote_float16_and_reject_float64_overflow(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.sciml.operators import ConformalUQCalibrator

        for mode in ("sample_max", "pixel_wise"):
            with self.subTest(mode=mode):
                cal = ConformalUQCalibrator(mode=mode)
                mean_cal = np.zeros((19, 1), dtype=np.float16)
                scale_cal = np.ones_like(mean_cal)
                targets = np.arange(1, 20, dtype=np.float16)[:, None]
                self.assertEqual(cal.fit(mean_cal, scale_cal, targets), 18.0)
                lo, hi = cal.intervals(mean_cal[:1], np.full((1, 1), 4000, dtype=np.float16))
                np.testing.assert_array_equal(lo, [[-72000.0]])
                np.testing.assert_array_equal(hi, [[72000.0]])

                mean_cal = mean_cal.astype(np.float64)
                scale_cal = scale_cal.astype(np.float64)
                self.assertEqual(cal.fit(mean_cal, scale_cal, 2 * scale_cal), 2.0)
                with self.assertRaisesRegex(ValueError, "half-width"):
                    cal.intervals(np.array([[0.0]]), np.array([[1e308]]))
                for mean in (1e308, -1e308):
                    with self.assertRaisesRegex(ValueError, "endpoints"):
                        cal.intervals(np.array([[mean]]), np.array([[4e307]]))
                lo, hi = cal.intervals(np.array([[0.0]]), np.array([[4e307]]))
                np.testing.assert_array_equal(lo, [[-8e307]])
                np.testing.assert_array_equal(hi, [[8e307]])

    def test_conformal_trajectory_exact_rank_coverages(self) -> None:
        from fractions import Fraction
        from itertools import permutations

        import numpy as np

        from argesim_benchmarks.solvers.sciml.operators import ConformalUQCalibrator

        covered = 0
        for z1, z2, z3 in permutations((1.0, 2.0, 3.0)):
            targets = np.repeat([z1, z2], 10)[:, None]
            cal = ConformalUQCalibrator()
            self.assertEqual(cal.fit(np.zeros_like(targets), np.ones_like(targets), targets), max(z1, z2))
            self.assertEqual(cal.n_cal, 20)
            self.assertEqual(cal.calibration_metadata["rank"], 19)
            lower, upper = cal.intervals(np.zeros((1, 1)), np.ones((1, 1)))
            covered += bool(lower[0, 0] <= z3 <= upper[0, 0])
        self.assertEqual(covered, 4)
        self.assertEqual(Fraction(covered, 6), Fraction(2, 3))

        targets = np.repeat([1.0, 2.0], 10)[:, None]
        mean, scale = np.zeros_like(targets), np.ones_like(targets)
        cal = ConformalUQCalibrator()
        with self.assertRaisesRegex(ValueError, "trajectory.*N_cal=2, rank=3"):
            cal.fit_trajectories(mean, scale, targets, trajectory_ids=[11] * 10 + [47] * 10)
        self.assertEqual(
            cal.fit_trajectories(mean, scale, targets, trajectory_ids=[11] * 10 + [47] * 10,
                                 allow_insufficient=True),
            np.inf,
        )
        self.assertEqual(cal.n_cal, 2)
        self.assertEqual(cal.calibration_metadata, {
            "calibration_unit": "trajectory",
            "coverage_target": "simultaneous_trajectory",
            "raw_sample_count": 20,
            "trajectory_count": 2,
            "rank_unit_count": 2,
            "rank": 3,
            "observation_rule": "all_supplied_entries_per_trajectory_id",
        })
        lower, upper = cal.intervals(mean, scale)
        self.assertTrue(np.isneginf(lower).all())
        self.assertTrue(np.isposinf(upper).all())

        # All 12 possible test ranks are equiprobable. The permutation of the
        # remaining 11 scores cannot affect either threshold, so enumerate ranks only.
        flat_covered = grouped_covered = 0
        group_ids = np.repeat(np.arange(11), 10)
        for test_rank in range(1, 13):
            scores = [rank for rank in range(1, 13) if rank != test_rank]
            targets = np.repeat(scores, 10)[:, None]
            mean, scale = np.zeros_like(targets), np.ones_like(targets)
            cal = ConformalUQCalibrator()
            cal.fit(mean, scale, targets)
            self.assertEqual(cal.calibration_metadata["rank"], 100)
            _, upper = cal.intervals(np.zeros((1, 1)), np.ones((1, 1)))
            flat_covered += bool(test_rank <= upper[0, 0])
            cal.fit_trajectories(mean, scale, targets, trajectory_ids=group_ids)
            self.assertEqual(cal.calibration_metadata["rank"], 11)
            _, upper = cal.intervals(np.zeros((1, 1)), np.ones((1, 1)))
            grouped_covered += bool(test_rank <= upper[0, 0])
        self.assertEqual(Fraction(flat_covered, 12), Fraction(5, 6))
        self.assertEqual(Fraction(grouped_covered, 12), Fraction(11, 12))

    def test_conformal_trajectory_minimum_for_finite_ninety_percent_band(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.sciml.operators import ConformalUQCalibrator

        targets = np.arange(1, 10, dtype=float)
        mean, scale = np.zeros_like(targets), np.ones_like(targets)
        cal = ConformalUQCalibrator()
        with self.assertRaisesRegex(ValueError, "N_cal=8, rank=9"):
            cal.fit_trajectories(mean[:8], scale[:8], targets[:8], trajectory_ids=list(range(8)))
        self.assertEqual(cal.fit_trajectories(mean, scale, targets, trajectory_ids=list(range(9))), 9.0)
        self.assertEqual(cal.calibration_metadata["rank"], 9)

        cal.alpha = np.nextafter(0.1, 0.0)
        with self.assertRaisesRegex(ValueError, "N_cal=9, rank=10"):
            cal.fit_trajectories(mean, scale, targets, trajectory_ids=list(range(9)))
        self.assertEqual(cal.quantile, 9.0)
        self.assertEqual(cal.calibration_metadata["rank"], 9)

        cal.alpha = 0.7
        self.assertEqual(cal.fit_trajectories(mean, scale, targets, trajectory_ids=list(range(9))), 3.0)
        self.assertEqual(cal.fit(mean, scale, targets), 3.0)
        self.assertEqual(cal.calibration_metadata["rank"], 3)

    def test_conformal_trajectory_matches_retained_time_axis_and_is_order_invariant(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.sciml.operators import ConformalUQCalibrator

        targets = np.arange(1, 12 * 3 * 8 + 1, dtype=float).reshape(12, 3, 2, 2, 2)
        scale = np.broadcast_to(np.array([1.0, 2.0, 4.0])[None, :, None, None, None], targets.shape)
        mean = np.zeros_like(targets)
        sample = ConformalUQCalibrator()
        expected = sample.fit(mean, scale, targets)
        self.assertEqual(expected, 272.0)
        flat = tuple(values.reshape(36, 2, 2, 2) for values in (mean, scale, targets))
        ids = np.repeat(np.arange(12), 3)
        # Time-major order interleaves rows from distinct groups. Reverse group order and relabel.
        interleaved = np.arange(36).reshape(12, 3)[::-1].T.ravel()
        cal = ConformalUQCalibrator()
        cases = (
            (flat, ids),
            (tuple(values[interleaved] for values in flat),
             [("run", (int(17 - group), "snapshot")) for group in ids[interleaved]]),
            (tuple(np.tile(values, (2, 1, 1, 1)) for values in flat), np.tile(ids, 2)),
        )
        for arrays, keys in cases:
            self.assertEqual(cal.fit_trajectories(*arrays, trajectory_ids=keys), expected)
            self.assertEqual(cal.n_cal, 12)
            np.testing.assert_array_equal(cal.intervals(mean, scale), sample.intervals(mean, scale))

    def test_conformal_trajectory_uses_local_scales_and_unequal_group_lengths(self) -> None:
        import numpy as np
        import torch

        from argesim_benchmarks.solvers.sciml.operators import ConformalUQCalibrator

        targets = np.array([[4.0, 1.0]] * 9 + [[40.0, 1.0], [1.0, 6.0], [3.0, 1.0]])
        scale = np.ones_like(targets)
        scale[9, 0] = 40.0
        ids = torch.tensor([*range(9), 3, 3, 6])
        cal = ConformalUQCalibrator()
        self.assertEqual(cal.fit_trajectories(np.zeros_like(targets), scale, targets, trajectory_ids=ids), 6.0)
        self.assertEqual(cal.calibration_metadata["raw_sample_count"], 12)
        self.assertEqual(cal.calibration_metadata["rank_unit_count"], 9)
        _, upper = cal.intervals(np.zeros_like(targets), scale)
        self.assertEqual(upper[9, 0], 240.0)
        self.assertEqual(upper[10, 1], 6.0)

    def test_conformal_trajectory_failed_refits_preserve_all_calibration_state(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.sciml.operators import ConformalUQCalibrator

        mean = np.zeros(9)
        scale = np.ones(9)
        targets = np.arange(1.0, 10.0)
        valid_ids = list(range(9))
        cal = ConformalUQCalibrator()
        cal.fit_trajectories(mean, scale, targets, trajectory_ids=valid_ids)
        expected = cal.intervals(mean, scale)
        metadata = cal.calibration_metadata.copy()
        invalid_ids = (
            None, [], "abcdefghi", np.arange(9).reshape(9, 1),
            *([*valid_ids[:-1], key] for key in (None, float("nan"), float("inf"), {}, [], "", True, (1, None))),
        )
        with self.assertRaisesRegex(TypeError, "trajectory_ids"):
            cal.fit_trajectories(mean, scale, targets)
        for ids in invalid_ids:
            with self.subTest(ids=ids):
                with self.assertRaisesRegex(ValueError, "trajectory"):
                    cal.fit_trajectories(mean, scale, targets, trajectory_ids=ids)
        for values in ((mean, scale, targets[:-1]), (mean, scale, np.full(9, np.nan)),
                       (mean, np.full(9, np.inf), targets)):
            with self.assertRaisesRegex(ValueError, "shape|finite"):
                cal.fit_trajectories(*values, trajectory_ids=valid_ids)
        with self.assertRaisesRegex(ValueError, "scores must be finite"):
            cal.fit_trajectories(mean - 1e308, scale, mean + 1e308, trajectory_ids=valid_ids)
        with self.assertRaisesRegex(ValueError, "rank=3"):
            cal.fit_trajectories(mean, scale, targets, trajectory_ids=[0] * 6 + [1] * 3)
        cal.mode = "pixel_wise"
        with self.assertRaisesRegex(ValueError, "requires mode='sample_max'"):
            cal.fit_trajectories(mean, scale, targets, trajectory_ids=valid_ids)
        self.assertEqual(cal.calibration_metadata, metadata)
        self.assertEqual(cal.n_cal, 9)
        self.assertEqual(cal.quantile, 9.0)
        np.testing.assert_array_equal(cal.intervals(mean, scale), expected)
        with self.assertRaisesRegex(ValueError, "half-width"):
            cal.intervals(np.zeros(1), np.array([1e308]))
        with self.assertRaisesRegex(ValueError, "endpoints"):
            cal.intervals(np.array([1e308]), np.array([1e307]))

    def test_conformal_trajectory_unique_ids_match_existing_sample_intervals(self) -> None:
        import numpy as np

        from argesim_benchmarks.experiments.sciml_operator_study import generate_coupled_diffusion_dataset
        from argesim_benchmarks.solvers.sciml.operators import ConformalUQCalibrator

        _, _, keys = generate_coupled_diffusion_dataset(19, 3, seed=42201)
        self.assertEqual(len(keys), len(set(keys)))
        targets = np.arange(19 * 8, dtype=float).reshape(19, 2, 2, 2)
        mean, scale = targets * 0.75, np.broadcast_to([0.5, 2.0], targets.shape)
        cal = ConformalUQCalibrator()
        baseline = cal.fit(mean, scale, targets)
        baseline_intervals = cal.intervals(mean[:4], scale[:4])
        self.assertEqual(cal.calibration_metadata["calibration_unit"], "sample")
        self.assertIsNone(cal.calibration_metadata["trajectory_count"])
        self.assertEqual(cal.fit_trajectories(mean, scale, targets, trajectory_ids=keys), baseline)
        self.assertEqual(cal.calibration_metadata["trajectory_count"], 19)
        self.assertEqual(cal.calibration_metadata["rank"], 18)
        np.testing.assert_array_equal(cal.intervals(mean[:4], scale[:4]), baseline_intervals)

    def test_conformal_trajectory_pipeline_passes_calibration_ids_and_fixed_horizon_metadata(self) -> None:
        from unittest.mock import patch

        import numpy as np
        import torch

        from argesim_benchmarks.experiments import sciml_operator_study as study

        def fixed_dataset(n_samples, n_grid, *, seed, **kwargs):
            inputs = np.arange(1, n_samples * 8 + 1, dtype=np.float32).reshape(n_samples, 2, 2, 2)
            keys = [seed * 10000 + 7 * i for i in range(n_samples)]
            return inputs, 2 * inputs + 1, keys

        class FixedOperator(torch.nn.Module):
            def forward(self, inputs):
                return inputs / 2

            def forward_with_uncertainty(self, inputs):
                return self(inputs), torch.ones_like(inputs)

            def forward_with_diagnostics(self, inputs):
                return self(inputs), {
                    "blend_alpha": [0.0], "fallback_evaluated_count": len(inputs),
                    "fallback_triggered": True,
                }

        calls = []

        class ObservedCalibrator(study.ConformalUQCalibrator):
            def fit_trajectories(self, mean, scale, targets, *, trajectory_ids):
                calls.append((list(trajectory_ids), targets.copy()))
                return super().fit_trajectories(mean, scale, targets, trajectory_ids=trajectory_ids)

        with (
            patch.object(study, "generate_coupled_diffusion_dataset", side_effect=fixed_dataset),
            patch.object(study, "_train_torch_operator", return_value=(FixedOperator(), 0.0, 0)),
            patch.object(study, "_strang_coupled_step", side_effect=lambda inputs: inputs),
            patch.object(study, "ConformalUQCalibrator", ObservedCalibrator),
            patch.object(study, "NEURALOP_AVAILABLE", False),
        ):
            uq = study._run_coupled_diffusion_benchmark(seeds=(42,), epochs=1, n_train=64)["uq_calibration"]

        inputs, targets, keys = fixed_dataset(120, 13, seed=42201)
        _, _, cal_idx, _ = study.split_train_select_cal_test(keys, inputs)
        [(actual_ids, actual_targets)] = calls
        self.assertEqual(actual_ids, [keys[i] for i in cal_idx])
        np.testing.assert_array_equal(actual_targets, targets[cal_idx])
        baseline = study.ConformalUQCalibrator()
        expected = baseline.fit(inputs[cal_idx] / 2, np.ones_like(actual_targets), actual_targets)
        self.assertEqual(uq["conformal_q_hat"], expected)
        self.assertEqual(uq["calibration_unit"], "trajectory")
        self.assertEqual(uq["coverage_target"], "simultaneous_field_at_fixed_horizon")
        self.assertEqual(uq["raw_sample_count"], len(cal_idx))
        self.assertEqual(uq["trajectory_count"], len(actual_ids))
        self.assertEqual(uq["rank_unit_count"], baseline.n_cal)
        self.assertEqual(uq["rank"], baseline.calibration_metadata["rank"])
        self.assertEqual(uq["observation_rule"], "all_channels_and_grid_coordinates_at_fixed_horizon_per_trajectory")
        self.assertEqual(uq["observation_horizon"], 0.4)

    def test_hybrid_solver_uses_a_floor_for_the_blend_width(self) -> None:
        import math

        import torch

        from argesim_benchmarks.solvers.sciml.operators import HybridCorrectedSolver

        model = HybridCorrectedSolver(
            physics_op=lambda x: 2 * x,
            residual_op=torch.nn.Identity(),
            residual_scale=0.5,
            fallback_fn=lambda x: -torch.ones_like(x),
            ood_threshold=5e-7,
            hard_switch_threshold=0.01,
        )
        reference = torch.ones(1, 1, 4, 8, dtype=torch.float64)
        model.calibrate_ood_baseline(reference)
        probe = reference * (1 + 1e-6)
        with torch.inference_mode():
            output, diagnostics = model.forward_with_diagnostics(probe)
        score, = diagnostics["ood_score"]
        alpha, = diagnostics["blend_alpha"]
        self.assertAlmostEqual(score, 1e-6, delta=1e-12)
        # With the width floor the exponent is -1/4. The bare threshold gives -1.
        self.assertAlmostEqual(alpha, math.exp(-0.25), delta=1e-8)
        torch.testing.assert_close(output, alpha * 2.5 * probe - (1 - alpha))

    def test_hybrid_report_distinguishes_weights_from_executed_branches(self) -> None:
        import math

        import torch

        from argesim_benchmarks.solvers.sciml.operators import HybridCorrectedSolver

        model = HybridCorrectedSolver(
            physics_op=lambda x: 2 * x,
            residual_op=torch.nn.Identity(),
            residual_scale=0.5,
            fallback_fn=lambda x: -torch.ones_like(x),
            ood_threshold=1.0,
            hard_switch_threshold=10.0,
        )
        reference = torch.ones(1, 1, 4, 8, dtype=torch.float64)
        model.calibrate_ood_baseline(reference)
        # Constant fields change only RMS energy. Invert the smooth weight.
        weights = (5e-7, 1e-5, 0.9995, 0.99)
        probe = torch.cat([reference * (2 + math.sqrt(-math.log(w))) for w in weights])
        with torch.inference_mode():
            output, report = model.forward_with_diagnostics(probe)
        self.assertTrue(report["fallback_triggered"])
        self.assertEqual(report["fallback_evaluated_count"], 3)
        self.assertEqual(report["hybrid_evaluated_count"], 3)
        self.assertEqual(report["blend_alpha"][0], 0.0)
        for actual, expected in zip(report["blend_alpha"][1:], weights[1:], strict=True):
            self.assertAlmostEqual(actual, expected, delta=1e-13)
        torch.testing.assert_close(output[0], -torch.ones_like(probe[0]))
        torch.testing.assert_close(output[2], 2.5 * probe[2])
        for i in (1, 3):
            torch.testing.assert_close(output[i], weights[i] * 2.5 * probe[i] - (1 - weights[i]))

    def test_hybrid_calibration_buffers_control_hard_switch(self) -> None:
        import math

        import torch

        from argesim_benchmarks.solvers.sciml.operators import HybridCorrectedSolver

        # The four input levels are exact in both formats. Only the buffer varies.
        levels = torch.tensor([5, 5, 5, 5 - 2**-21], dtype=torch.float32)
        training = levels[:, None, None, None].expand(-1, 1, 4, 8).contiguous()
        probe = torch.full((1, 1, 4, 8), 8.0, dtype=torch.float32)
        rms = math.sqrt(439804630138881 / 17592186044416)
        self.assertLess(5 - 2**-22, rms)
        self.assertLess(rms, 5)
        for dtype in (torch.float32, torch.float64):
            rounded = dtype == torch.float32
            energy = 5.0 if rounded else rms
            score = (8 - energy) / energy
            for soft in (0.595, 0.25):
                model = HybridCorrectedSolver(
                    physics_op=torch.ones_like,
                    residual_op=torch.nn.Identity(),
                    residual_scale=0.0,
                    fallback_fn=torch.zeros_like,
                    ood_threshold=soft,
                    hard_switch_threshold=0.6,
                ).to(dtype=dtype)
                model.calibrate_ood_baseline(training)
                self.assertEqual(model.train_energy_mean.dtype, dtype)
                self.assertEqual(model.train_energy_mean.item(), energy)
                self.assertEqual(model.train_hf_ratio.item(), 0.0)
                with torch.inference_mode():
                    field, diag = model.forward_with_diagnostics(probe)
                alpha = math.exp(-((0.6 - soft) / soft) ** 2) if rounded else 0.0
                fallback = not rounded or soft == 0.25
                self.assertAlmostEqual(diag["ood_score"][0], score, delta=1e-14)
                self.assertAlmostEqual(diag["blend_alpha"][0], alpha, delta=1e-14)
                self.assertIs(diag["fallback_triggered"], fallback)
                self.assertEqual(diag["fallback_evaluated_count"], int(fallback))
                self.assertEqual(diag["hybrid_evaluated_count"], int(rounded))
                expected = torch.full_like(probe, alpha if fallback else 1.0)
                torch.testing.assert_close(field, expected, rtol=0, atol=0)

            # DC and Nyquist powers are in the ratio 9:1 for alternating 1, 2.
            alternating = torch.tensor([1, 2] * 4, dtype=torch.float64).repeat(1, 1, 4, 1)
            model.calibrate_ood_baseline(alternating)
            self.assertEqual(model.train_hf_ratio.dtype, dtype)
            self.assertEqual(model.train_hf_ratio.item(), torch.tensor(0.1, dtype=dtype).item())

    def test_hybrid_solver_ood_fallback_recovers_classical(self) -> None:
        import torch

        from argesim_benchmarks.solvers.sciml.operators import (
            FNO2d,
            HybridCorrectedSolver,
        )

        torch.manual_seed(9)
        physics_fn = lambda x: 0.5 * x  # noqa: E731
        bad_res = FNO2d(in_channels=2, out_channels=2, hidden_channels=8, modes=(4, 4))
        hybrid = HybridCorrectedSolver(
            physics_op=physics_fn,
            residual_op=bad_res,
            residual_scale=2.0,
            fallback_fn=physics_fn,
            ood_threshold=0.2,
            hard_switch_threshold=0.5,
        )
        x_train = 0.1 * torch.randn(16, 2, 13, 13)
        hybrid.calibrate_ood_baseline(x_train)

        # OOD amplified input must trigger full fallback (alpha == 0)
        x_ood = 3.0 * torch.randn(4, 2, 13, 13)
        with torch.inference_mode():
            out, diag = hybrid.forward_with_diagnostics(x_ood)
        self.assertTrue(diag["fallback_triggered"])
        self.assertTrue(all(a < 0.01 for a in diag["blend_alpha"]))
        torch.testing.assert_close(out, physics_fn(x_ood), atol=1e-5, rtol=1e-5)

        # Non-finite (NaN / Inf) residual output must hard-switch cleanly without NaN propagation
        class NonFiniteResidual(torch.nn.Module):
            def forward(self, inp: torch.Tensor) -> torch.Tensor:
                res = torch.zeros_like(inp)
                res[0, 0, 0, 0] = float("nan")
                res[1, 0, 0, 0] = float("inf")
                return res

        hybrid_nf = HybridCorrectedSolver(
            physics_op=physics_fn,
            residual_op=NonFiniteResidual(),
            residual_scale=1.0,
            fallback_fn=physics_fn,
            ood_threshold=0.2,
            hard_switch_threshold=0.5,
        )
        hybrid_nf.calibrate_ood_baseline(x_train)
        with torch.inference_mode():
            out_nf, diag_nf = hybrid_nf.forward_with_diagnostics(x_ood)
        self.assertTrue(torch.isfinite(out_nf).all().item())
        self.assertTrue(diag_nf["fallback_triggered"])
        torch.testing.assert_close(out_nf, physics_fn(x_ood), atol=1e-5, rtol=1e-5)

        # In-distribution batch must skip fallback_fn completely; mixed batch runs only OOD subset
        fb_calls: list[int] = []

        def tracked_fb(inp: torch.Tensor) -> torch.Tensor:
            fb_calls.append(int(inp.shape[0]))
            return physics_fn(inp)

        hybrid_lazy = HybridCorrectedSolver(
            physics_op=physics_fn,
            residual_op=bad_res,
            residual_scale=0.1,
            fallback_fn=tracked_fb,
            ood_threshold=1.0,
            hard_switch_threshold=2.0,
        )
        hybrid_lazy.calibrate_ood_baseline(x_train)
        with torch.inference_mode():
            _, diag_id = hybrid_lazy.forward_with_diagnostics(x_train[:4])
            self.assertFalse(diag_id["fallback_triggered"])
            self.assertEqual(diag_id["fallback_evaluated_count"], 0)
            self.assertEqual(fb_calls, [])

            mixed = torch.cat((x_train[:1], x_ood[:1]), dim=0)
            _, diag_mix = hybrid_lazy.forward_with_diagnostics(mixed)
            self.assertTrue(diag_mix["fallback_triggered"])
            self.assertEqual(diag_mix["fallback_evaluated_count"], 1)
            self.assertEqual(fb_calls, [1])

    @unittest.skipUnless(NEURALOP_AVAILABLE, "requires neuralop")
    def test_neuralop_parity_wrappers(self) -> None:
        import torch

        from argesim_benchmarks.solvers.sciml.operators import build_neuralop_reference

        x = torch.randn(2, 2, 13, 13)
        for fam in ("FNO", "TFNO", "UNO"):
            m = build_neuralop_reference(
                fam, in_channels=2, out_channels=2, hidden_channels=6, modes=(6, 6)
            )
            self.assertIsNotNone(m)
            with torch.inference_mode():
                self.assertEqual(m(x).shape, (2, 2, 13, 13))

    def test_negative_results_rollout_and_small_budget(self) -> None:
        import torch

        from argesim_benchmarks.experiments.sciml_operator_study import (
            _run_negative_results_study,
        )

        torch.set_num_threads(1)
        neg = _run_negative_results_study(seed=2027, epochs=12)
        self.assertTrue(neg["autoregressive_rollout_1d"]["blew_up"])
        self.assertGreater(neg["autoregressive_rollout_1d"]["error_growth_ratio"], 2.0)
        self.assertTrue(neg["small_sample_budget_n8"]["classical_wins"])
        c18 = neg["c18_identification_gap"]
        self.assertEqual(c18["kind"], "synthetic")
        self.assertEqual(c18["sampling_hz"], 5.0)
        self.assertIn("C18-SYNTHETIC-v1; training; 5 Hz from 100 Hz source grid",
                      c18["provenance"])


if __name__ == "__main__":
    unittest.main()
