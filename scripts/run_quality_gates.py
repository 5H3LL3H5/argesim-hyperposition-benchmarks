"""Automated 6-gate engineering quality harness for the ARGESIM grand revision."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
GATES_DIR = ROOT / "docs" / "quality" / "grand_revision" / "gates"
DOCKER_BOOK_IMAGE = "argesim-book-toolchain:trixie"

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_ENV_BLOCKER = 2
EXIT_SKIPPED_EXTENDED = 3

STATUS_FOR_CODE = {
    EXIT_PASS: "PASS",
    EXIT_FAIL: "FAIL",
    EXIT_ENV_BLOCKER: "ENV_BLOCKER",
    EXIT_SKIPPED_EXTENDED: "SKIPPED_EXTENDED",
}

ALL_GATES = (
    "fast",
    "numerical",
    "laboratory",
    "scientific",
    "publication",
    "extended_research",
)


def _git_commit() -> str | None:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except OSError:
        pass
    return None


def _hardware_info() -> dict[str, Any]:
    logical_cpus = os.cpu_count() or 1
    physical_cores: int | None = None
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        pairs: set[tuple[str, str]] = set()
        phys_id = "0"
        core_id = ""
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                if core_id:
                    pairs.add((phys_id, core_id))
                phys_id = "0"
                core_id = ""
            elif ":" in line:
                key, val = [part.strip() for part in line.split(":", 1)]
                if key == "physical id":
                    phys_id = val
                elif key == "core id":
                    core_id = val
        if core_id:
            pairs.add((phys_id, core_id))
        if pairs:
            physical_cores = len(pairs)

    ram_total_gib: float | None = None
    ram_avail_gib: float | None = None
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        vals: dict[str, int] = {}
        for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if ":" in line:
                k, rest = line.split(":", 1)
                parts = rest.strip().split()
                if parts and parts[0].isdigit():
                    vals[k] = int(parts[0])
        if "MemTotal" in vals:
            ram_total_gib = round(vals["MemTotal"] / (1024.0 * 1024.0), 2)
        if "MemAvailable" in vals:
            ram_avail_gib = round(vals["MemAvailable"] / (1024.0 * 1024.0), 2)

    return {
        "logical_cpus": logical_cpus,
        "physical_cores": physical_cores,
        "ram_total_gib": ram_total_gib,
        "ram_available_gib": ram_avail_gib,
    }


def _can_import(python_exe: str, module: str) -> bool:
    try:
        proc = subprocess.run(
            [python_exe, "-c", f"import {module}"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _find_ruff() -> str | None:
    which_ruff = shutil.which("ruff")
    if which_ruff:
        return which_ruff
    local_ruff = Path.home() / ".local" / "bin" / "ruff"
    if local_ruff.is_file() and os.access(local_ruff, os.X_OK):
        return str(local_ruff)
    return None


def _find_python_with_candidates(
    env_var: str, candidates: list[Path]
) -> str:
    env_val = os.environ.get(env_var)
    if env_val:
        return env_val
    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
    return sys.executable


def _has_docker_image(image: str) -> bool:
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return False
    try:
        proc = subprocess.run(
            [docker_bin, "image", "inspect", image],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def resolve_toolchain(gate: str = "all") -> dict[str, Any]:
    need_sciml = gate in {"scientific", "all"}
    need_dae = gate in {"numerical", "all"}
    need_book = gate in {"publication", "all"}

    ruff_bin = _find_ruff()
    sciml_python = _find_python_with_candidates(
        "ARGESIM_SCIML_PYTHON",
        [
            ROOT / ".venv-sciml" / "bin" / "python",
            Path("/home/lstenzel/argesim-findings-review-v922/ops-venv312/bin/python"),
        ],
    )
    dae_python = _find_python_with_candidates(
        "ARGESIM_DAE_PYTHON",
        [ROOT / ".venv-dae" / "bin" / "python"],
    )
    sciml_required = ("torch", "neuralop", "numpy", "scipy")
    sciml_missing = (
        [pkg for pkg in sciml_required if not _can_import(sciml_python, pkg)]
        if need_sciml
        else None
    )
    return {
        "python": sys.executable,
        "ruff": ruff_bin,
        "sciml_python": sciml_python,
        "sciml_has_torch": ("torch" not in sciml_missing) if sciml_missing is not None else None,
        "sciml_missing_packages": sciml_missing,
        "dae_python": dae_python,
        "dae_has_casadi": _can_import(dae_python, "casadi") if need_dae else None,
        "gxx": shutil.which("g++"),
        "pdftoppm": shutil.which("pdftoppm"),
        "pdftotext": shutil.which("pdftotext"),
        "xelatex": shutil.which("xelatex"),
        "local_pymupdf": _can_import(sys.executable, "pymupdf") if need_book else None,
        "docker": shutil.which("docker"),
        "docker_book_image": DOCKER_BOOK_IMAGE,
        "docker_book_image_ready": (
            _has_docker_image(DOCKER_BOOK_IMAGE) if need_book else None
        ),
    }


def _tail(text: str, limit: int = 2000) -> str:
    if len(text) <= limit:
        return text
    return "... [truncated]\n" + text[-limit:]


def _run_step(
    name: str,
    cmd: list[str] | None,
    *,
    env: dict[str, str] | None = None,
    cwd: Path = ROOT,
    timeout_s: int = 120,
    missing_reason: str | None = None,
    missing_code: int = EXIT_ENV_BLOCKER,
    preserve_env_blocker: bool = False,
) -> dict[str, Any]:
    if cmd is None or not cmd[0]:
        return {
            "name": name,
            "command": cmd,
            "exit_code": missing_code,
            "status": STATUS_FOR_CODE[missing_code],
            "duration_s": 0.0,
            "note": missing_reason or "Required executable not found",
            "stdout_tail": "",
            "stderr_tail": "",
        }
    merged_env = {
        **os.environ,
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        **(env or {}),
    }
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            env=merged_env,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        dt = round(time.perf_counter() - t0, 3)
        if proc.returncode == 0:
            code = EXIT_PASS
        elif preserve_env_blocker and proc.returncode == EXIT_ENV_BLOCKER:
            code = EXIT_ENV_BLOCKER
        else:
            code = EXIT_FAIL
        return {
            "name": name,
            "command": cmd,
            "exit_code": code,
            "raw_returncode": proc.returncode,
            "status": STATUS_FOR_CODE[code],
            "duration_s": dt,
            "stdout_tail": _tail(proc.stdout),
            "stderr_tail": _tail(proc.stderr),
        }
    except FileNotFoundError as exc:
        dt = round(time.perf_counter() - t0, 3)
        return {
            "name": name,
            "command": cmd,
            "exit_code": missing_code,
            "status": STATUS_FOR_CODE[missing_code],
            "duration_s": dt,
            "note": str(exc),
            "stdout_tail": "",
            "stderr_tail": "",
        }
    except subprocess.TimeoutExpired:
        dt = round(time.perf_counter() - t0, 3)
        return {
            "name": name,
            "command": cmd,
            "exit_code": EXIT_FAIL,
            "status": "FAIL",
            "duration_s": dt,
            "note": f"Timed out after {timeout_s}s",
            "stdout_tail": "",
            "stderr_tail": "",
        }


def _aggregate_code(steps: list[dict[str, Any]]) -> int:
    codes = {int(step["exit_code"]) for step in steps}
    if EXIT_FAIL in codes:
        return EXIT_FAIL
    if EXIT_ENV_BLOCKER in codes:
        return EXIT_ENV_BLOCKER
    if EXIT_SKIPPED_EXTENDED in codes and codes == {EXIT_SKIPPED_EXTENDED}:
        return EXIT_SKIPPED_EXTENDED
    return EXIT_PASS


def run_fast_gate(toolchain: dict[str, Any]) -> dict[str, Any]:
    py = toolchain["python"]
    ruff_bin = toolchain["ruff"]
    steps: list[dict[str, Any]] = [
        _run_step("compileall", [py, "-m", "compileall", "-q", "."]),
        _run_step(
            "ruff_check",
            [ruff_bin, "check", "--no-fix", "."] if ruff_bin else None,
            missing_reason="ruff binary not found in PATH or ~/.local/bin/ruff",
            missing_code=EXIT_ENV_BLOCKER,
        ),
        _run_step("check_ascii", [py, "scripts/check_ascii.py"]),
        _run_step(
            "merge_revision_state_check",
            [py, "scripts/merge_revision_state.py", "--check"],
        ),
        _run_step(
            "build_studienbuch_check",
            [py, "scripts/build_studienbuch.py", "--check", "--expected-edition", "v12.0"],
        ),
        _run_step(
            "fast_core_unit_tests",
            [
                py,
                "-m",
                "unittest",
                "tests.test_runner",
                "tests.test_argesim_catalog",
                "tests.test_studienbuch_befunde",
                "tests.test_explicit_solvers",
                "tests.test_des_scheduler",
                "tests.test_hypertime",
                "tests.test_root_solver",
                "tests.test_qss_solver",
            ],
        ),
        _run_step(
            "fast_smoke_benchmarks",
            [
                py,
                "-m",
                "argesim_benchmarks.cli",
                "run-suite",
                "--profile",
                "smoke",
                "--benchmark",
                "C01",
                "--benchmark",
                "C02",
                "--benchmark",
                "C04",
                "--benchmark",
                "C06",
                "--benchmark",
                "C08",
                "--benchmark",
                "C22",
            ],
        ),
    ]
    code = _aggregate_code(steps)
    return {
        "gate": "fast",
        "exit_code": code,
        "status": STATUS_FOR_CODE[code],
        "steps": steps,
    }


def _discover_tests(patterns: list[str]) -> list[str]:
    modules: list[str] = []
    tests_dir = ROOT / "tests"
    for pat in patterns:
        for path in sorted(tests_dir.glob(pat)):
            mod = f"tests.{path.stem}"
            if mod not in modules:
                modules.append(mod)
    return modules


def run_numerical_gate(
    toolchain: dict[str, Any], *, strict_idas: bool = False
) -> dict[str, Any]:
    py = toolchain["python"]
    test_modules = _discover_tests(
        [
            "test_convergence.py",
            "test_explicit_solvers.py",
            "test_embedded23.py",
            "test_qss_solver.py",
            "test_advanced_qss.py",
            "test_backward_and_log_qss.py",
            "test_mixed_qss.py",
            "test_qss_high_order_contacts.py",
            "test_qss_calendar_regressions.py",
            "test_root_solver.py",
            "test_dae.py",
            "test_pde_method_of_lines.py",
            "test_hybrid_runtime.py",
            "test_verif_*.py",
            "test_mms_*.py",
            "test_differential_*.py",
        ]
    )
    run_dae_separately = bool(
        toolchain.get("dae_has_casadi")
        and toolchain.get("dae_python")
        and "tests.test_dae" in test_modules
    )
    core_test_modules = (
        [m for m in test_modules if m != "tests.test_dae"]
        if run_dae_separately
        else test_modules
    )
    steps: list[dict[str, Any]] = [
        _run_step(
            "numerical_verification_unittest",
            [py, "-m", "unittest", *core_test_modules],
            timeout_s=240,
        )
    ]
    if run_dae_separately:
        steps.append(
            _run_step(
                "dae_casadi_unittest",
                [toolchain["dae_python"], "-m", "unittest", "tests.test_dae"],
                timeout_s=240,
            )
        )
    kernels_dir = ROOT / "argesim_benchmarks" / "kernels"
    if kernels_dir.is_dir():
        build_script = kernels_dir / "build_kernels.py"
        if build_script.is_file():
            steps.append(
                _run_step(
                    "cpp20_kernels_build_and_test",
                    [py, str(build_script), "--test"],
                    missing_code=EXIT_ENV_BLOCKER,
                )
            )
        elif toolchain["gxx"]:
            steps.append(
                {
                    "name": "cpp20_kernels_check",
                    "command": None,
                    "exit_code": EXIT_PASS,
                    "status": "PASS",
                    "duration_s": 0.0,
                    "note": "g++ available; awaiting M2 build_kernels.py",
                }
            )
    if strict_idas and not toolchain["dae_has_casadi"]:
        steps.append(
            _run_step(
                "strict_idas_check",
                None,
                missing_reason="casadi/IDAS unavailable in ARGESIM_DAE_PYTHON",
                missing_code=EXIT_ENV_BLOCKER,
            )
        )
    elif toolchain["dae_has_casadi"]:
        steps.append(
            _run_step(
                "c21_dae_idas_reference",
                [toolchain["dae_python"], "scripts/c21_dae_reference.py"],
            )
        )
    code = _aggregate_code(steps)
    return {
        "gate": "numerical",
        "exit_code": code,
        "status": STATUS_FOR_CODE[code],
        "steps": steps,
    }


def _isolated_python_cmd(py: str, *args: str) -> list[str]:
    return ["env", "-u", "PYTHONPATH", "-u", "PYTHONHOME", py, "-I", "-B", *args]


def _disk_tmpdir_env() -> dict[str, str]:
    try:
        from tools.review_workflows.resource_controller import resolve_disk_tmpdir

        tmp_path = resolve_disk_tmpdir(create=True, ensure_disk_backed=True)
    except Exception:  # noqa: BLE001
        env_tmp = os.environ.get("TMPDIR", "").strip()
        if env_tmp and not env_tmp.startswith("/tmp"):
            tmp_path = Path(env_tmp)
        else:
            tmp_path = Path.home() / ".cache" / "argesim-tmp" / "gates"
        tmp_path.mkdir(parents=True, exist_ok=True)
    tmp_str = str(tmp_path)
    return {"TMPDIR": tmp_str, "TMP": tmp_str, "TEMP": tmp_str}


def run_laboratory_gate(toolchain: dict[str, Any]) -> dict[str, Any]:
    py = toolchain["python"]
    labs_dir = ROOT / "labs"
    steps: list[dict[str, Any]] = []
    if not labs_dir.is_dir():
        steps.append(
            {
                "name": "labs_directory_present",
                "command": None,
                "exit_code": EXIT_FAIL,
                "status": "FAIL",
                "duration_s": 0.0,
                "note": "labs/ directory not yet populated (M3 deliverable)",
                "stdout_tail": "",
                "stderr_tail": "",
            }
        )
        return {
            "gate": "laboratory",
            "exit_code": EXIT_FAIL,
            "status": "FAIL",
            "steps": steps,
        }

    disk_env = _disk_tmpdir_env()

    field_loader = labs_dir / "_shared" / "field_loader.py"
    if field_loader.is_file():
        steps.append(
            _run_step(
                "field_archives_verify",
                _isolated_python_cmd(py, str(field_loader), "--verify"),
                env=disk_env,
            )
        )

    lab_tests = _discover_tests(
        ["test_labs_*.py", "test_cp2_pdes_lab.py", "test_cp2_modal_lab.py"]
    )
    if lab_tests:
        unittest_runner = (
            "import sys, unittest; "
            "sys.path.insert(0, '.'); "
            "suite = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:]); "
            "res = unittest.TextTestRunner(verbosity=1).run(suite); "
            "sys.exit(0 if res.wasSuccessful() and res.testsRun > 0 else 1)"
        )
        steps.append(
            _run_step(
                "lab_unittest_suite",
                _isolated_python_cmd(py, "-c", unittest_runner, *lab_tests),
                env=disk_env,
                timeout_s=240,
            )
        )

    required_11 = (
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
    lab_dirs = sorted(
        p for p in labs_dir.iterdir() if p.is_dir() and not p.name.startswith("_")
    )
    from labs._shared.lab_runtime import verify_integrity_manifests

    sha_t0 = time.perf_counter()
    sha_failures: list[str] = []
    sha_checked = 0
    for lab in lab_dirs:
        try:
            manifest_report = verify_integrity_manifests(lab)
        except (OSError, ValueError, FileNotFoundError) as exc:
            sha_failures.append(f"{lab.name}: {exc}")
            continue
        sha_checked += int(manifest_report.get("results_checked", 0)) + int(
            manifest_report.get("source_checked", 0)
        )
        if manifest_report.get("status") != "ok":
            sha_failures.append(
                f"{lab.name}: results={manifest_report.get('results_manifest')}, "
                f"source={manifest_report.get('source_manifest')}, "
                f"uncovered={manifest_report.get('uncovered_files')}"
            )
    sha_dt = round(time.perf_counter() - sha_t0, 3)
    steps.append(
        {
            "name": "lab_sha256sums_verify",
            "command": None,
            "exit_code": EXIT_FAIL if sha_failures else EXIT_PASS,
            "status": "FAIL" if sha_failures else "PASS",
            "duration_s": sha_dt,
            "note": (
                f"Verified {sha_checked} SHA256SUMS entries across {len(lab_dirs)} labs"
                if not sha_failures
                else "; ".join(sha_failures[:10])
            ),
            "stdout_tail": "",
            "stderr_tail": "\n".join(sha_failures),
        }
    )

    for lab in lab_dirs:
        missing = [item for item in required_11 if not (lab / item).exists()]
        has_impl = (lab / "impl.py").is_file() or (lab / "impl.cpp").is_file()
        if not has_impl:
            missing.append("impl.py|impl.cpp")
        if missing:
            steps.append(
                {
                    "name": f"lab_contract_{lab.name}",
                    "command": None,
                    "exit_code": EXIT_FAIL,
                    "status": "FAIL",
                    "duration_s": 0.0,
                    "note": f"Missing 11-part contract entries: {missing}",
                    "stdout_tail": "",
                    "stderr_tail": "",
                }
            )
            continue
        steps.append(
            _run_step(
                f"lab_evaluate_{lab.name}",
                _isolated_python_cmd(py, str(lab / "evaluate.py")),
                cwd=lab,
                env=disk_env,
                timeout_s=180,
                preserve_env_blocker=True,
            )
        )

    code = _aggregate_code(steps) if steps else EXIT_FAIL
    return {
        "gate": "laboratory",
        "exit_code": code,
        "status": STATUS_FOR_CODE[code],
        "steps": steps,
    }


def run_scientific_gate(toolchain: dict[str, Any]) -> dict[str, Any]:
    steps: list[dict[str, Any]] = []
    sciml_py = toolchain["sciml_python"]
    missing = list(toolchain.get("sciml_missing_packages") or [])
    if not toolchain.get("sciml_has_torch") and "torch" not in missing:
        missing.insert(0, "torch")
    if missing:
        steps.append(
            _run_step(
                "sciml_runtime_preflight",
                None,
                missing_reason=(
                    f"Missing required scientific package(s) {missing} in SciML interpreter ({sciml_py}); "
                    "set ARGESIM_SCIML_PYTHON or create .venv-sciml"
                ),
                missing_code=EXIT_ENV_BLOCKER,
            )
        )
        return {
            "gate": "scientific",
            "exit_code": EXIT_ENV_BLOCKER,
            "status": "ENV_BLOCKER",
            "steps": steps,
        }

    sci_tests = _discover_tests(
        [
            "test_cp2_accuracy.py",
            "test_cp2_operators.py",
            "test_sciml_*.py",
            "test_mpc_*.py",
        ]
    )
    if sci_tests:
        steps.append(
            _run_step(
                "scientific_sciml_mpc_tests",
                [sciml_py, "-m", "unittest", *sci_tests],
                timeout_s=240,
            )
        )

    manifests_dir = (
        ROOT / "docs" / "quality" / "grand_revision" / "traceability" / "manifests"
    )
    has_manifests = manifests_dir.is_dir() and any(manifests_dir.glob("*.json"))
    trace_cmd = [toolchain["python"], "scripts/verify_traceability.py"]
    if has_manifests:
        trace_cmd.append("--check-files")
    else:
        trace_cmd.append("--allow-empty")
    steps.append(_run_step("traceability_manifests_verify", trace_cmd))
    steps.append(
        _run_step(
            "revision_state_consistency",
            [toolchain["python"], "scripts/merge_revision_state.py", "--check"],
        )
    )
    code = _aggregate_code(steps)
    return {
        "gate": "scientific",
        "exit_code": code,
        "status": STATUS_FOR_CODE[code],
        "steps": steps,
    }


def run_publication_gate(
    toolchain: dict[str, Any], *, full_pdf: bool = False
) -> dict[str, Any]:
    py = toolchain["python"]
    steps: list[dict[str, Any]] = []
    native_ok = bool(toolchain["xelatex"] and toolchain["local_pymupdf"])
    docker_ok = bool(toolchain["docker"] and toolchain["docker_book_image_ready"])

    if not native_ok and not docker_ok:
        steps.append(
            _run_step(
                "book_toolchain_available",
                None,
                missing_reason=(
                    "Neither native xelatex+pymupdf nor Docker image "
                    f"{DOCKER_BOOK_IMAGE} is available"
                ),
                missing_code=EXIT_ENV_BLOCKER,
            )
        )
        return {
            "gate": "publication",
            "exit_code": EXIT_ENV_BLOCKER,
            "status": "ENV_BLOCKER",
            "steps": steps,
        }

    if native_ok:
        steps.append(
            _run_step(
                "verify_published_pdf_native",
                [py, "scripts/build_studienbuch.py", "--verify-pdf", "--volume", "all"],
            )
        )
    else:
        steps.append(
            _run_step(
                "verify_published_pdf_docker",
                [
                    str(toolchain["docker"]),
                    "run",
                    "--rm",
                    "-v",
                    f"{ROOT}:/work:ro",
                    "-w",
                    "/work",
                    DOCKER_BOOK_IMAGE,
                    "python3",
                    "scripts/build_studienbuch.py",
                    "--verify-pdf",
                    "--volume",
                    "all",
                ],
                timeout_s=180,
            )
        )

    masters_dir = ROOT / "book" / "masters"
    builder = ROOT / "book" / "build" / "build_books.py"
    volume_names = (
        "ARGESIM_Band_I_Grundlagen.pdf",
        "ARGESIM_Band_II_Solvertechnik.pdf",
        "ARGESIM_Band_III_Anwendungen.pdf",
        "ARGESIM_SOLVER_STUDY.pdf",
    )

    with tempfile.TemporaryDirectory(prefix="argesim-pub-gate-") as tmp_pub:
        stage_out = Path(tmp_pub)
        if masters_dir.is_dir() and any(masters_dir.glob("*.tex")) and builder.is_file():
            build_step = _run_step(
                "canonical_book_build",
                [py, str(builder), "--output-dir", str(stage_out)],
                timeout_s=900,
                preserve_env_blocker=True,
            )
            steps.append(build_step)
            pdf_targets = [
                stage_out / name for name in volume_names if (stage_out / name).is_file()
            ]
            if not pdf_targets:
                pdf_targets = [
                    ROOT / "docs" / name
                    for name in volume_names
                    if (ROOT / "docs" / name).is_file()
                ]
        elif masters_dir.is_dir() and any(masters_dir.glob("*.tex")):
            pdf_targets = [
                ROOT / "docs" / name
                for name in volume_names
                if (ROOT / "docs" / name).is_file()
            ]
        else:
            pdf_targets = [ROOT / "docs" / "ARGESIM_SOLVER_STUDY.pdf"]

        for pdf_path in pdf_targets:
            if not pdf_path.is_file():
                continue
            page_spec = "all" if (full_pdf or masters_dir.is_dir()) else "1-5"
            twoside_blank_flag = (
                ["--allow-even-blank-pages"]
                if pdf_path.name != "ARGESIM_SOLVER_STUDY.pdf"
                else []
            )
            if not native_ok and docker_ok:
                resolved_pdf = pdf_path.resolve()
                resolved_root = ROOT.resolve()
                if resolved_pdf.is_relative_to(resolved_root):
                    mounts = ["-v", f"{resolved_root}:/work:ro"]
                    container_pdf = f"/work/{resolved_pdf.relative_to(resolved_root).as_posix()}"
                else:
                    mounts = [
                        "-v",
                        f"{resolved_root}:/work:ro",
                        "-v",
                        f"{resolved_pdf.parent}:/stage_out:ro",
                    ]
                    container_pdf = f"/stage_out/{resolved_pdf.name}"
                cmd = [
                    str(toolchain["docker"]),
                    "run",
                    "--rm",
                    *mounts,
                    "-w",
                    "/work",
                    DOCKER_BOOK_IMAGE,
                    "python3",
                    "scripts/render_pdf_pages.py",
                    container_pdf,
                    "--pages",
                    page_spec,
                    "--dpi",
                    "72",
                    "--require-german-umlauts",
                    "--pymupdf",
                    *twoside_blank_flag,
                ]
            else:
                cmd = [
                    py,
                    "scripts/render_pdf_pages.py",
                    str(pdf_path),
                    "--pages",
                    page_spec,
                    "--dpi",
                    "72",
                    "--require-german-umlauts",
                    "--pymupdf",
                    *twoside_blank_flag,
                ]
            steps.append(
                _run_step(
                    f"pdf_visual_text_check_{pdf_path.stem}",
                    cmd,
                    timeout_s=600,
                    preserve_env_blocker=True,
                )
            )

    code = _aggregate_code(steps)
    return {
        "gate": "publication",
        "exit_code": code,
        "status": STATUS_FOR_CODE[code],
        "steps": steps,
    }


def run_extended_research_gate(
    toolchain: dict[str, Any],
    hardware: dict[str, Any],
    *,
    run_extended: bool = False,
) -> dict[str, Any]:
    deferred = [
        "cp2-qss-langlauf (full 350,000-step D2Q9 + QSS3/4 cavity run)",
        "large-N PDES C19R/string distributed scaling sweep",
        "extended Neural Operator hyperparameter & OOD grid sweep",
    ]
    if not run_extended:
        return {
            "gate": "extended_research",
            "exit_code": EXIT_SKIPPED_EXTENDED,
            "status": "SKIPPED_EXTENDED",
            "hardware_limits": hardware,
            "deferred_workloads": deferred,
            "steps": [
                {
                    "name": "extended_research_policy",
                    "command": None,
                    "exit_code": EXIT_SKIPPED_EXTENDED,
                    "status": "SKIPPED_EXTENDED",
                    "duration_s": 0.0,
                    "note": (
                        "Non-blocking extended research gate skipped on local "
                        f"{hardware['physical_cores']}-core / {hardware['ram_total_gib']} GiB "
                        "host; pass --run-extended to run the bounded C01 definition check."
                    ),
                }
            ],
        }
    py = toolchain["python"]
    steps = [
        _run_step(
            "c01_definition_bounded",
            [
                py,
                "-m",
                "argesim_benchmarks.cli",
                "run-suite",
                "--profile",
                "definition",
                "--benchmark",
                "C01",
            ],
            timeout_s=300,
        )
    ]
    code = _aggregate_code(steps)
    return {
        "gate": "extended_research",
        "exit_code": code,
        "status": STATUS_FOR_CODE[code],
        "hardware_limits": hardware,
        "deferred_workloads": deferred,
        "steps": steps,
    }


def _render_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Quality Gate Report: `{report['gate']}`",
        "",
        f"- **Status**: `{report['status']}` (exit code `{report['exit_code']}`)",
        f"- **Timestamp (UTC)**: `{report['timestamp_utc']}`",
        f"- **Git Commit**: `{report.get('git_commit') or 'unknown'}`",
        f"- **Host**: `{report['hardware']['physical_cores']}` physical core(s), "
        f"`{report['hardware']['logical_cpus']}` logical CPU(s), "
        f"`{report['hardware']['ram_total_gib']}` GiB RAM "
        f"(`{report['hardware']['ram_available_gib']}` GiB available)",
        f"- **Total Duration**: `{report['duration_s']:.3f}s`",
        "",
        "## Steps",
        "",
        "| Step | Status | Exit | Duration (s) | Note |",
        "|---|---|---:|---:|---|",
    ]
    for step in report.get("steps", []):
        note = str(step.get("note") or "").replace("|", "/")
        lines.append(
            f"| `{step['name']}` | `{step['status']}` | `{step['exit_code']}` | "
            f"{step.get('duration_s', 0.0):.3f} | {note} |"
        )
    if "deferred_workloads" in report:
        lines.extend(["", "## Deferred Extended Workloads", ""])
        for item in report["deferred_workloads"]:
            lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def _write_report(gate_name: str, report: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{gate_name}_report.json"
    md_path = out_dir / f"{gate_name}_report.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")
    md_path.write_text(_render_markdown(report), encoding="ascii")


def execute_gate(
    gate: str,
    *,
    out_dir: Path = GATES_DIR,
    strict_idas: bool = False,
    full_pdf: bool = False,
    run_extended: bool = False,
) -> tuple[int, dict[str, Any]]:
    toolchain = resolve_toolchain(gate)
    hardware = _hardware_info()
    commit = _git_commit()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def finalize(raw: dict[str, Any], started: float) -> dict[str, Any]:
        return {
            **raw,
            "timestamp_utc": ts,
            "git_commit": commit,
            "hardware": hardware,
            "toolchain": toolchain,
            "duration_s": round(time.perf_counter() - started, 3),
        }

    if gate == "all":
        t_all = time.perf_counter()
        sub_reports: dict[str, dict[str, Any]] = {}
        blocking_codes: list[int] = []
        summary_steps: list[dict[str, Any]] = []
        for gname in ALL_GATES:
            code, rep = execute_gate(
                gname,
                out_dir=out_dir,
                strict_idas=strict_idas,
                full_pdf=full_pdf,
                run_extended=run_extended,
            )
            sub_reports[gname] = rep
            if gname != "extended_research" or code == EXIT_FAIL:
                blocking_codes.append(code)
            summary_steps.append(
                {
                    "name": gname,
                    "status": rep["status"],
                    "exit_code": code,
                    "duration_s": rep["duration_s"],
                    "note": f"See {gname}_report.json",
                }
            )
        if EXIT_FAIL in blocking_codes:
            overall_code = EXIT_FAIL
        elif EXIT_ENV_BLOCKER in blocking_codes:
            overall_code = EXIT_ENV_BLOCKER
        else:
            overall_code = EXIT_PASS
        all_report = finalize(
            {
                "gate": "all",
                "exit_code": overall_code,
                "status": STATUS_FOR_CODE[overall_code],
                "steps": summary_steps,
                "sub_gates": {k: v["status"] for k, v in sub_reports.items()},
            },
            t_all,
        )
        _write_report("all", all_report, out_dir)
        return overall_code, all_report

    t0 = time.perf_counter()
    if gate == "fast":
        raw = run_fast_gate(toolchain)
    elif gate == "numerical":
        raw = run_numerical_gate(toolchain, strict_idas=strict_idas)
    elif gate == "laboratory":
        raw = run_laboratory_gate(toolchain)
    elif gate == "scientific":
        raw = run_scientific_gate(toolchain)
    elif gate == "publication":
        raw = run_publication_gate(toolchain, full_pdf=full_pdf)
    elif gate == "extended_research":
        raw = run_extended_research_gate(
            toolchain, hardware, run_extended=run_extended
        )
    else:
        raise ValueError(f"Unknown gate: {gate}")

    report = finalize(raw, t0)
    _write_report(gate, report, out_dir)
    return int(report["exit_code"]), report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--gate",
        choices=(*ALL_GATES, "all"),
        default="fast",
        help="Quality gate to execute",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=GATES_DIR,
        help="Output directory for <gate>_report.{json,md}",
    )
    parser.add_argument(
        "--strict-idas",
        action="store_true",
        help="Require CasADi/IDAS in numerical gate (exit 2 if absent)",
    )
    parser.add_argument(
        "--full-pdf",
        action="store_true",
        help="Render all PDF pages in publication gate",
    )
    parser.add_argument(
        "--run-extended",
        action="store_true",
        help="Run bounded extended_research tasks instead of skipping",
    )
    args = parser.parse_args(argv)

    code, report = execute_gate(
        args.gate,
        out_dir=args.output_dir.resolve(),
        strict_idas=args.strict_idas,
        full_pdf=args.full_pdf,
        run_extended=args.run_extended,
    )
    print(
        f"Gate '{args.gate}': {report['status']} (exit {code}, {report['duration_s']:.2f}s) "
        f"-> {args.output_dir / (args.gate + '_report.json')}"
    )
    if code != 0:
        for step in report.get("steps", []):
            if step.get("status") in {"FAIL", "ENV_BLOCKER"}:
                note = str(step.get("note") or "").strip()
                stderr_tail = str(step.get("stderr_tail") or "").strip()[-500:]
                parts = [p for p in (note, stderr_tail) if p]
                detail = " | ".join(parts) if parts else "no details"
                print(f"  [{step['status']}] {step['name']}: {detail}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
