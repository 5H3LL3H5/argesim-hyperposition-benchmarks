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
        # A lab entry point prepends its own tests package to the spawn path.
        # Use the shared checker with each implementation's actual configuration.
        from labs._shared.lab_runtime import run_cpp_self_check

        for lab_name in (
            "core_bachelor",
            "cp2_operatoren",
            "kavitaet_verlauf",
            "kavitaet_vollgitter",
            "modaloperator",
            "pdes_partitionierung",
            "physik_residual",
        ):
            with self.subTest(lab=lab_name):
                res = run_cpp_self_check(LABS_DIR / lab_name)
                self.assertIn(res["status"], {"ok", "compiled_ok"})

    def test_field_loader_cache_verification_and_security(self) -> None:
        import hashlib
        import io
        import zipfile
        from labs._shared.field_loader import load_field_index, read_field_member

        with tempfile.TemporaryDirectory(prefix="argesim-field-sec-") as tmp:
            root = Path(tmp)
            pakete = root / "pakete"
            cache = root / "cache"
            pakete.mkdir()
            cache.mkdir()

            def _make_zip_bytes(member_name: str, payload: bytes) -> bytes:
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                    zf.writestr(member_name, payload)
                return buf.getvalue()

            bytes_a = _make_zip_bytes("field.txt", b"archive-A-payload")
            bytes_b = _make_zip_bytes("field.txt", b"archive-B-payload")
            (pakete / "A.zip.001").write_bytes(bytes_a)
            (pakete / "B.zip.001").write_bytes(bytes_b)
            sha_a = hashlib.sha256(bytes_a).hexdigest()
            sha_b = hashlib.sha256(bytes_b).hexdigest()
            index_path = pakete / "Feldpakete.json"
            index_path.write_text(
                json.dumps(
                    {
                        "A.zip": {"parts": ["A.zip.001"], "sha256": sha_a, "size": len(bytes_a)},
                        "B.zip": {"parts": ["B.zip.001"], "sha256": sha_b, "size": len(bytes_b)},
                    }
                ),
                encoding="ascii",
            )
            self.assertEqual(sorted(load_field_index(index_path)), ["A.zip", "B.zip"])

            backup_cache = os.environ.get("ARGESIM_FIELD_CACHE")
            backup_pakete = os.environ.get("ARGESIM_FIELD_PAKETE_DIR")
            try:
                os.environ["ARGESIM_FIELD_CACHE"] = str(cache)
                os.environ["ARGESIM_FIELD_PAKETE_DIR"] = str(pakete)

                # Cache miss populates archive-keyed cache + sidecar; collision prevented
                got_a = read_field_member("A.zip", "field.txt", index_path=index_path)
                got_b = read_field_member("B.zip", "field.txt", index_path=index_path)
                self.assertEqual(got_a, b"archive-A-payload")
                self.assertEqual(got_b, b"archive-B-payload")
                self.assertEqual(
                    read_field_member("A.zip", "field.txt", index_path=index_path),
                    b"archive-A-payload",
                )

                # Path traversal must be rejected
                for bad_member in ("../escape.txt", "/etc/passwd", "dir\\file.txt", ""):
                    with self.subTest(bad_member=bad_member):
                        with self.assertRaises(ValueError):
                            read_field_member("A.zip", bad_member, index_path=index_path)

                # Corrupt cached file must fail explicitly on SHA-256 mismatch
                cached_a = cache / sha_a / "field.txt"
                cached_a.write_bytes(b"corrupted-bytes!!")
                with self.assertRaises(ValueError):
                    read_field_member("A.zip", "field.txt", index_path=index_path)

                # Remove sidecar so unverified cache file is checked against archive -> still fails
                sidecar_a = cached_a.with_name("field.txt.sha256.json")
                sidecar_a.unlink()
                with self.assertRaises(ValueError):
                    read_field_member("A.zip", "field.txt", index_path=index_path)

                # Unverified read (verify=False) must NOT poison subsequent verify=True reads
                bad_c_bytes = _make_zip_bytes("field.txt", b"unverified-tampered")
                (pakete / "C.zip.001").write_bytes(bad_c_bytes)
                expected_sha_c = hashlib.sha256(b"canonical-archive-c").hexdigest()
                idx_payload = json.loads(index_path.read_text(encoding="ascii"))
                idx_payload["C.zip"] = {
                    "parts": ["C.zip.001"],
                    "sha256": expected_sha_c,
                    "size": len(bad_c_bytes),
                }
                index_path.write_text(json.dumps(idx_payload), encoding="ascii")
                got_c_unverified = read_field_member(
                    "C.zip", "field.txt", index_path=index_path, verify=False
                )
                self.assertEqual(got_c_unverified, b"unverified-tampered")
                self.assertFalse((cache / expected_sha_c / "field.txt").exists())
                with self.assertRaises(ValueError):
                    read_field_member("C.zip", "field.txt", index_path=index_path, verify=True)

                # A sidecar explicitly marked archive_verified=False must also be rejected
                cached_b = cache / sha_b / "field.txt"
                sidecar_b = cached_b.with_name("field.txt.sha256.json")
                meta_b = json.loads(sidecar_b.read_text(encoding="ascii"))
                self.assertTrue(meta_b.get("archive_verified"))
                meta_b["archive_verified"] = False
                sidecar_b.write_text(json.dumps(meta_b), encoding="ascii")
                with self.assertRaises(ValueError):
                    read_field_member("B.zip", "field.txt", index_path=index_path, verify=True)
            finally:
                if backup_cache is None:
                    os.environ.pop("ARGESIM_FIELD_CACHE", None)
                else:
                    os.environ["ARGESIM_FIELD_CACHE"] = backup_cache
                if backup_pakete is None:
                    os.environ.pop("ARGESIM_FIELD_PAKETE_DIR", None)
                else:
                    os.environ["ARGESIM_FIELD_PAKETE_DIR"] = backup_pakete

    def test_me08_qss_event_derivative_reset_and_sha256sums(self) -> None:
        from labs._mini_experiments.me08_quantization_accuracy import run as me08_run
        from tools.review_workflows.w06_laboratory_audit import verify_sha256sums_file

        me08_dir = LABS_DIR / "_mini_experiments" / "me08_quantization_accuracy"
        sha_res = verify_sha256sums_file(me08_dir, me08_dir / "SHA256SUMS")
        self.assertTrue(sha_res["ok"], sha_res)
        self.assertEqual(me08_run.main(["--seed", "0"]), 0)
        x2_coarse, ev2_coarse = me08_run.run_qss_decay(2, 0.01, t_end=3.0)
        x2_fine, ev2_fine = me08_run.run_qss_decay(2, 0.00015625, t_end=3.0)
        x3_coarse, ev3_coarse = me08_run.run_qss_decay(3, 0.01, t_end=3.0)
        x3_fine, ev3_fine = me08_run.run_qss_decay(3, 0.00015625, t_end=3.0)
        import math
        exact = math.exp(-3.0)
        self.assertLess(abs(x2_fine - exact), abs(x2_coarse - exact) * 0.05)
        self.assertLess(abs(x3_fine - exact), abs(x3_coarse - exact) * 0.05)
        self.assertAlmostEqual(ev2_fine / ev2_coarse, 8.0, delta=0.5)
        self.assertGreaterEqual(ev3_fine / ev3_coarse, 3.4)
        self.assertLessEqual(ev3_fine / ev3_coarse, 4.5)

    def test_all_twenty_labs_integrity_manifests_and_config_runtime(self) -> None:
        from labs._shared.lab_runtime import verify_integrity_manifests
        from tools.review_workflows.w06_laboratory_audit import verify_sha256sums_file

        for lab_name in EXPECTED_LABS:
            lab = LABS_DIR / lab_name
            with self.subTest(lab=lab_name):
                res_check = verify_sha256sums_file(lab, lab / "results" / "SHA256SUMS")
                src_check = verify_sha256sums_file(lab, lab / "SHA256SUMS")
                self.assertTrue(res_check["ok"], res_check["errors"])
                self.assertTrue(src_check["ok"], src_check["errors"])
                full = verify_integrity_manifests(lab)
                self.assertEqual(full["status"], "ok", full)
                self.assertEqual(full["uncovered_files"], [])

                cfg = json.loads((lab / "config" / "lab_config.json").read_text(encoding="ascii"))
                self.assertIn("deterministic_seed", cfg)
                self.assertIn("thread_env", cfg)
                self.assertEqual(cfg["thread_env"].get("OMP_NUM_THREADS"), "1")
                self.assertIn("parameters", cfg)
                self.assertIn("tolerances", cfg)
                self.assertIn("required_dependencies", cfg)

                exercises = (lab / "exercises.md").read_text(encoding="ascii")
                self.assertIn("State Variables & Governing Equations", exercises)
                self.assertIn("Loesungshinweis", exercises)

    def test_evaluate_write_mode_and_negative_contracts(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-eval-neg-") as tmp:
            tmp_root = Path(tmp)
            labs_copy = tmp_root / "labs"
            labs_copy.mkdir()
            shutil.copytree(LABS_DIR / "_shared", labs_copy / "_shared")
            lab = labs_copy / "core_bachelor"
            shutil.copytree(LABS_DIR / "core_bachelor", lab)

            # 1. Default read-only mode writes nothing; --write persists ASCII manifests
            out_dir = tmp_root / "written"
            proc_ro = subprocess.run(
                ["env", "-u", "PYTHONPATH", "-u", "PYTHONHOME", sys.executable, "-I", "-B", str(lab / "evaluate.py")],
                cwd=lab,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc_ro.returncode, 0, proc_ro.stderr)
            rep_ro = json.loads(proc_ro.stdout)
            self.assertEqual(rep_ro["written_files"], [])
            self.assertFalse((lab / "results" / "evaluation_summary.json").exists())

            proc_wr = subprocess.run(
                [
                    "env",
                    "-u",
                    "PYTHONPATH",
                    "-u",
                    "PYTHONHOME",
                    sys.executable,
                    "-I",
                    "-B",
                    str(lab / "evaluate.py"),
                    "--write",
                    "--output-dir",
                    str(out_dir),
                ],
                cwd=lab,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc_wr.returncode, 0, proc_wr.stderr)
            rep_wr = json.loads(proc_wr.stdout)
            self.assertTrue(rep_wr["write_mode"])
            self.assertEqual(len(rep_wr["written_files"]), 2)
            self.assertTrue((out_dir / "evaluation_summary.json").is_file())
            self.assertTrue((out_dir / "artifact_manifest.json").is_file())

            # 2. Missing g++ when has_cpp20_impl=true must return env_blocker (exit 2), not pass
            env_no_gxx = os.environ.copy()
            env_no_gxx.pop("PYTHONPATH", None)
            env_no_gxx.pop("PYTHONHOME", None)
            env_no_gxx["PATH"] = str(tmp_root / "empty_bin")
            (tmp_root / "empty_bin").mkdir()
            proc_nogxx = subprocess.run(
                [sys.executable, "-I", "-B", str(lab / "evaluate.py")],
                cwd=lab,
                env=env_no_gxx,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc_nogxx.returncode, 2, proc_nogxx.stdout)
            self.assertEqual(json.loads(proc_nogxx.stdout)["status"], "env_blocker")

            # 3. Empty or all-skipped test suite must fail (exit 1)
            test_file = lab / "tests" / "test_lab.py"
            orig_test = test_file.read_bytes()
            test_file.write_text(
                'import unittest\nclass Empty(unittest.TestCase):\n    pass\n',
                encoding="ascii",
            )
            proc_empty = subprocess.run(
                ["env", "-u", "PYTHONPATH", "-u", "PYTHONHOME", sys.executable, "-I", "-B", str(lab / "evaluate.py")],
                cwd=lab,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc_empty.returncode, 1)
            self.assertEqual(json.loads(proc_empty.stdout)["status"], "fail")

            test_file.write_text(
                'import unittest\nclass Skipped(unittest.TestCase):\n'
                '    @unittest.skip("forced skip")\n'
                '    def test_one(self): pass\n',
                encoding="ascii",
            )
            proc_skip = subprocess.run(
                ["env", "-u", "PYTHONPATH", "-u", "PYTHONHOME", sys.executable, "-I", "-B", str(lab / "evaluate.py")],
                cwd=lab,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc_skip.returncode, 1)
            self.assertEqual(json.loads(proc_skip.stdout)["status"], "fail")

            # 4. Tampered source file caught by SHA256SUMS integrity check
            test_file.write_bytes(orig_test)
            (lab / "model.py").write_text(
                (lab / "model.py").read_text(encoding="ascii") + "\n# tampered\n",
                encoding="ascii",
            )
            proc_tamper = subprocess.run(
                ["env", "-u", "PYTHONPATH", "-u", "PYTHONHOME", sys.executable, "-I", "-B", str(lab / "evaluate.py")],
                cwd=lab,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc_tamper.returncode, 1)
            self.assertEqual(json.loads(proc_tamper.stdout)["status"], "fail")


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
