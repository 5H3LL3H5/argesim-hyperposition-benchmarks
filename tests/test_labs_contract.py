"""Contract, field-archive, C++20 kernel, and scaling tests for labs/ and performance."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
LABS_DIR = REPO_ROOT / "labs"
FIELD_LOADER = LABS_DIR / "_shared" / "field_loader.py"

EXPECTED_LABS = (
    "bildpruefung",
    "codano",
    "core_bachelor",
    "cp2_feldlabor",
    "cp2_genauigkeit",
    "cp2_operatoren",
    "cp_dynamik",
    "fno_benchmarks",
    "fno_transfer",
    "kavitaet_kleingitter",
    "kavitaet_verlauf",
    "kavitaet_vollgitter",
    "messplanung",
    "modaloperator",
    "operator_vergleich",
    "pdes_partitionierung",
    "physik_residual",
    "qss_pruefung",
    "revisionspruefung",
    "transferatlas",
)

REQUIRED_11 = (
    "README.md",
    "model.py",
    "config",
    "reference",
    "experiments",
    "results",
    "tests",
    "figures",
    "evaluate.py",
    "exercises.md",
)


class LabsContractTests(unittest.TestCase):
    def test_field_loader_verifies_feldpakete(self) -> None:
        self.assertTrue(FIELD_LOADER.is_file())
        proc = subprocess.run(
            [sys.executable, str(FIELD_LOADER), "--verify", "--json"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "pass")
        self.assertEqual(payload["archives_verified"], 10)

    def test_all_twenty_labs_satisfy_11_part_contract(self) -> None:
        actual = sorted(
            p.name for p in LABS_DIR.iterdir() if p.is_dir() and not p.name.startswith("_")
        )
        self.assertEqual(tuple(actual), EXPECTED_LABS)
        for lab_name in EXPECTED_LABS:
            lab = LABS_DIR / lab_name
            with self.subTest(lab=lab_name):
                for entry in REQUIRED_11:
                    self.assertTrue((lab / entry).exists(), f"{lab_name} missing {entry}")
                self.assertTrue(
                    (lab / "impl.py").is_file() or (lab / "impl.cpp").is_file(),
                    f"{lab_name} missing impl.py or impl.cpp",
                )
                sums_path = lab / "results" / "SHA256SUMS"
                self.assertTrue(
                    sums_path.is_file(),
                    f"{lab_name} missing results/SHA256SUMS",
                )
                import hashlib

                checked = 0
                for raw_line in sums_path.read_text(encoding="ascii").splitlines():
                    line = raw_line.strip()
                    if not line:
                        continue
                    expected_sha, rel_path = line.split("  ", 1)
                    target = lab / rel_path
                    self.assertTrue(
                        target.is_file(),
                        f"{lab_name} SHA256SUMS missing file: {rel_path}",
                    )
                    actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
                    self.assertEqual(
                        actual_sha,
                        expected_sha,
                        f"{lab_name} SHA256SUMS mismatch for {rel_path}",
                    )
                    checked += 1
                self.assertGreaterEqual(checked, 1, f"{lab_name} empty SHA256SUMS")

    def test_lab_evaluate_smoke_execution(self) -> None:
        # Verify representative fast Python & C++20 labs directly in unit tests
        # (all 20 labs are executed by run_quality_gates.py --gate laboratory).
        sample_labs = ("core_bachelor", "cp2_feldlabor", "cp2_genauigkeit", "codano", "pdes_partitionierung")
        for lab_name in sample_labs:
            lab = LABS_DIR / lab_name
            with self.subTest(lab=lab_name):
                if (
                    lab_name in {"cp2_feldlabor", "cp2_genauigkeit"}
                    and importlib.util.find_spec("numpy") is None
                ):
                    self.skipTest(f"{lab_name} requires numpy")
                proc = subprocess.run(
                    [sys.executable, str(lab / "evaluate.py")],
                    cwd=lab,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                report = json.loads(proc.stdout)
                self.assertEqual(report["lab_id"], lab_name)
                self.assertEqual(report["status"], "pass")

    def test_modaloperator_evaluate_passes_without_scipy(self) -> None:
        lab = LABS_DIR / "modaloperator"
        with tempfile.TemporaryDirectory(prefix="argesim-noscipy-") as tmp:
            sitecustomize = Path(tmp) / "sitecustomize.py"
            sitecustomize.write_text(
                "\n".join(
                    [
                        "import sys",
                        "",
                        "class _NoScipyFinder:",
                        "    def __init__(self, inner):",
                        "        self._inner = inner",
                        "    def find_spec(self, fullname, path=None, target=None):",
                        "        if fullname == 'scipy' or fullname.startswith('scipy.'):",
                        "            return None",
                        "        return self._inner.find_spec(fullname, path, target)",
                        "    def __getattr__(self, name):",
                        "        return getattr(self._inner, name)",
                        "",
                        "sys.meta_path[:] = [",
                        "    _NoScipyFinder(f) if hasattr(f, 'find_spec') else f",
                        "    for f in sys.meta_path",
                        "]",
                        "",
                    ]
                ),
                encoding="ascii",
            )
            env = os.environ.copy()
            existing_pp = env.get("PYTHONPATH")
            env["PYTHONPATH"] = (
                f"{tmp}{os.pathsep}{existing_pp}" if existing_pp else tmp
            )
            proc = subprocess.run(
                [sys.executable, str(lab / "evaluate.py")],
                cwd=lab,
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["lab_id"], "modaloperator")
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["skipped"], 1)

    @unittest.skipUnless(shutil.which("g++") is not None, "requires g++ compiler")
    def test_cpp_lab_implementations_compile_strictly(self) -> None:
        from labs.core_bachelor.impl import run_cpp_self_check

        for lab_name in (
            "core_bachelor",
            "kavitaet_verlauf",
            "modaloperator",
            "pdes_partitionierung",
            "physik_residual",
        ):
            with self.subTest(lab=lab_name):
                res = run_cpp_self_check(LABS_DIR / lab_name / "impl.cpp")
                self.assertIn(res["status"], {"ok", "compiled_ok"})


class ScalingAndTopologyTests(unittest.TestCase):
    def test_topology_worker_mode_and_karp_flatt(self) -> None:
        from argesim_benchmarks.parallel import (
            HostTopology,
            classify_worker_mode,
            compute_scaling_metrics,
            detect_host_topology,
        )

        topo = detect_host_topology()
        self.assertGreaterEqual(topo.physical_cores, 1)
        self.assertGreaterEqual(topo.logical_cpus, topo.physical_cores)
        self.assertGreaterEqual(topo.smt_threads, 1)

        fake_topo = HostTopology(
            physical_cores=2,
            logical_cpus=4,
            smt_threads=2,
            omp_num_threads="1",
            openblas_num_threads="1",
            mkl_num_threads="1",
        )
        self.assertEqual(classify_worker_mode(1, fake_topo), "serial")
        self.assertEqual(classify_worker_mode(2, fake_topo), "physical_cores")
        self.assertEqual(classify_worker_mode(4, fake_topo), "smt")

        # Karp-Flatt exact check: T(1)=1.0, T(2)=0.6 -> S=1/0.6=5/3, f_e=(2*0.6-1)/(1*1)=0.2
        strong = compute_scaling_metrics(1.0, 0.6, 2, scaling_type="strong", topology=fake_topo)
        self.assertAlmostEqual(strong.speedup, 1.0 / 0.6)
        self.assertAlmostEqual(strong.efficiency, 1.0 / 1.2)
        self.assertAlmostEqual(strong.karp_flatt_fe, 0.2)
        self.assertFalse(strong.negative_speedup)
        self.assertEqual(strong.worker_mode, "physical_cores")

        # Negative speedup detection: T(4)=1.25 > T(1)=1.0
        slow = compute_scaling_metrics(1.0, 1.25, 4, scaling_type="strong", topology=fake_topo)
        self.assertTrue(slow.negative_speedup)
        self.assertEqual(slow.worker_mode, "smt")

        # Weak scaling efficiency = T(1)/T(p), S_weak = p * E_weak.
        weak = compute_scaling_metrics(1.0, 1.25, 2, scaling_type="weak", topology=fake_topo)
        self.assertAlmostEqual(weak.efficiency, 0.8)
        self.assertAlmostEqual(weak.speedup, 1.6)
        self.assertFalse(weak.negative_speedup)
        weak_slow = compute_scaling_metrics(1.0, 2.5, 2, scaling_type="weak", topology=fake_topo)
        self.assertAlmostEqual(weak_slow.efficiency, 0.4)
        self.assertAlmostEqual(weak_slow.speedup, 0.8)
        self.assertTrue(weak_slow.negative_speedup)

    def test_perf_scaling_smoke_execution(self) -> None:
        from argesim_benchmarks.experiments.perf_scaling import run_scaling_suite

        env_backup = {
            k: os.environ.get(k)
            for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
        }
        try:
            for k in env_backup:
                os.environ[k] = "1"
            report = run_scaling_suite(profile="smoke", write=False)
        finally:
            for k, v in env_backup.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

        self.assertEqual(report["profile"], "smoke")
        benches = report["benchmarks"]
        self.assertIn("event_calendar_7way", benches)
        self.assertEqual(len(benches["event_calendar_7way"]["python_calendars"]), 7)
        self.assertIn("pdes_conservative_vs_timewarp", benches)
        self.assertIn("qss_vs_classical_scaling", benches)
        self.assertIn("cp1_cp2_worker_scaling", benches)


if __name__ == "__main__":
    unittest.main()
