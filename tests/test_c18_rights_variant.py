"""New source-tree tests; no original measurement data required."""
import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from argesim_benchmarks.models import c18_synthetic as synth
from argesim_benchmarks.models.c18_nonlinear_identification import (
    c18_synthetic_data, run_c18_tasks,
)
from scripts import c18_rights_guard as guard

ROOT = Path(__file__).resolve().parents[1]


class C18RightsVariantTests(unittest.TestCase):
    def test_packaged_and_lab_data_equal_generator(self):
        raw = synth.csv_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), guard.SYNTHETIC_SHA256)
        for name in ("argesim_benchmarks/data/c18_synthetic_traces.csv",
                     "labs/fno_benchmarks/results/daten/c18_synthetic_traces.csv"):
            self.assertEqual((ROOT/name).read_bytes(), raw)
        self.assertNotIn("c18_figure_traces.csv", (ROOT/"pyproject.toml").read_text())

    def test_all_methods_and_provenance(self):
        tr, va = c18_synthetic_data(sampling_hz=5)
        result = run_c18_tasks(tr, va, epochs=2, dynamic_seeds=(18,))
        self.assertEqual(result.training_data.kind, "synthetic")
        self.assertEqual(result.validation_data.kind, "synthetic")
        self.assertNotEqual(result.training_data.signal_sha256, result.validation_data.signal_sha256)
        self.assertEqual(result.first_scored_sample, 2)

    def test_independent_rehashed_archive_negative(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"release.zip"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("alias/data.csv", "time_s,thickening,force\n0,1,2\n")
            self.assertEqual(len(hashlib.sha256(path.read_bytes()).hexdigest()), 64)
            with self.assertRaises(guard.RightsReject):
                guard.check_archive(path)

    def test_old_blob_under_other_name(self):
        with self.assertRaises(guard.RightsReject):
            guard.check_tree({"alias.bin": "3a0ea097e44d2125b6814ce9fe557fcd1c315758"})

    def test_retired_field_names_and_fingerprints(self):
        for name in ("alt/C18.NPZ", "renamed/c18_modelle.npz"):
            with self.subTest(name=name), self.assertRaises(guard.RightsReject):
                guard.check_name(name)
        self.assertTrue({
            "35f66f9cafaad10e02e18078e82f37ff80760d2143f6b588ab1ba079cf01819c",
            "003bd9d8112b47a0d139b352ad1b88860241b3d3db0a5806891f2184257ae9b3",
            "de346dae5d531fa691ee0e63c32b5e4a784951ae81401b22ea907f88af19a408",
        }.issubset(guard.RESTRICTED_SHA256))
        guard.check_name("operator_vergleich/messung/basis64.npz")

    def test_deny_renamed_payload_in_split_field(self):
        import io
        from unittest.mock import patch

        def zipped(entries):
            result = io.BytesIO()
            with zipfile.ZipFile(result, "w") as archive:
                for name, payload in entries:
                    archive.writestr(name, payload)
            return result.getvalue()

        probe = zipped([("probe.npy", b"fixture only")])
        inner = zipped([("elsewhere/alias.bin", probe)])
        outer = zipped([("field.zip.001", inner[:53]), ("field.zip.002", inner[53:])])
        with zipfile.ZipFile(io.BytesIO(outer)) as z:
            guard.check_zip(z)
            bad = guard.RESTRICTED_SHA256 | {hashlib.sha256(probe).hexdigest()}
            with patch.object(guard, "RESTRICTED_SHA256", bad), self.assertRaises(guard.RightsReject):
                guard.check_zip(z)
