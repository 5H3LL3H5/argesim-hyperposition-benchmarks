"""No-fit C18 controls and model contract checks against synthetic inputs."""

import unittest
from copy import deepcopy

import numpy as np

from argesim_benchmarks.experiments.sciml_operator_study import _load_c18_negative_study_data
from labs.fno_benchmarks import model
from labs.fno_benchmarks.experiments import c18


class C18ComparisonProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        _, (_, _, output), _ = c18.load_sequences(None, None)
        # Compute ordinary metrics on the real synthetic output for this metadata
        # fixture. These arbitrary predictions are not evidence of fitted methods.
        self.report = {"c18": {
            "provenance": {
                "kind": "synthetic",
                "generator": "C18-SYNTHETIC-v1",
                "csv_sha256": "c6c65761b0261141d7dc439b14bd68df928229430b607c52dacc412494a65d17",
            },
            "sampling_hz": 100,
            "samples": [2000, 2000],
            "first_scored_index": 2,
            "methods": {
                name: {"validation": c18.metrics(np.full_like(output, level), output)}
                for name, level in zip(
                    ("published_arx", "refit_arx", "fno", "arx_fno"),
                    (0.0, 0.1, 0.2, 0.3),
                    strict=True,
                )
            },
        }}

    def test_comparison_accepts_matching_synthetic_controls(self) -> None:
        train, validation, provenance, controls = c18.load_operator_comparison(self.report)
        prior = self.report["c18"]
        self.assertEqual(provenance, prior["provenance"])
        self.assertEqual(controls, {key: val["validation"] for key, val in prior["methods"].items()})
        for (times, inputs, outputs), downsampled in zip(
            (train, validation), _load_c18_negative_study_data(), strict=True
        ):
            self.assertEqual((len(times), len(inputs), len(outputs)), (2000, 2000, 2000))
            self.assertAlmostEqual(times[1] - times[0], 0.01)
            self.assertAlmostEqual(times[-1], 19.99)
            np.testing.assert_array_equal(inputs[::20], downsampled.thickening)
            np.testing.assert_array_equal(outputs[::20], downsampled.force)

    def test_comparison_rejects_missing_historical_or_mixed_controls(self) -> None:
        with self.assertRaisesRegex(ValueError, "prior synthetic C18 controls report"):
            c18.load_operator_comparison({})
        for field in ("provenance", "sampling_hz", "samples", "first_scored_index"):
            with self.subTest(missing=field):
                bad = deepcopy(self.report)
                del bad["c18"][field]
                with self.assertRaisesRegex(ValueError, field):
                    c18.load_operator_comparison(bad)
        for field, value in (
            ("kind", "published_figure_reconstruction"),
            ("kind", "external_unverified"),
            ("generator", "another-generator"),
            ("csv_sha256", "0" * 64),
        ):
            with self.subTest(field=field, value=value):
                bad = deepcopy(self.report)
                bad["c18"]["provenance"][field] = value
                with self.assertRaisesRegex(ValueError, "provenance"):
                    c18.load_operator_comparison(bad)
        for field, value in (
            ("sampling_hz", 5), ("samples", [1999, 2000]),
            ("samples", [2000, 1999]), ("first_scored_index", 0),
        ):
            with self.subTest(field=field, value=value):
                bad = deepcopy(self.report)
                bad["c18"][field] = value
                with self.assertRaisesRegex(ValueError, field):
                    c18.load_operator_comparison(bad)
        bad = deepcopy(self.report)
        del bad["c18"]["methods"]["refit_arx"]
        with self.assertRaisesRegex(ValueError, "all four baseline controls"):
            c18.load_operator_comparison(bad)
        bad = deepcopy(self.report)
        del bad["c18"]["methods"]["refit_arx"]["validation"]
        with self.assertRaisesRegex(ValueError, "refit_arx.*validation RMSE"):
            c18.load_operator_comparison(bad)

    def test_model_documents_dimensionless_arx_without_extra_delay(self) -> None:
        self.assertIn("dimensionless C18 synthetic input and output", model.MODEL_SPEC.state_variables[0])
        self.assertIn("b0*u_k + b1*u_{k-1}, k >= 2", model.MODEL_SPEC.governing_equations[0])
        inputs = np.array([0.0, 0.0, 1.0, 0.0, 0.0])
        forecast = c18.rollout_arx(inputs, (0.0, 0.0), (0.0, 0.0, 2.0, 3.0))
        np.testing.assert_array_equal(forecast, [0.0, 0.0, 2.0, 3.0, 0.0])


if __name__ == "__main__":
    unittest.main()
