"""Compile and self-check the four C++20 reference/HPC kernels."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

KERNELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = KERNELS_DIR.parents[1]
DEFAULT_OUT_DIR = REPO_ROOT / "build" / "kernels"

KERNEL_SPECS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("cavity_d2q9", ("--verify", "--n", "21", "--steps", "50")),
    ("gruppen_qss34", ("--self-check", "--n", "13", "--t-end", "0.05")),
    ("rhs_vertrag", ("--self-check",)),
    ("calendar_bench", ("--self-check", "--events", "2000")),
)

CXXFLAGS = ("-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic")


def build_and_test(
    *,
    out_dir: Path,
    run_tests: bool = False,
    clean: bool = False,
    cxx: str | None = None,
) -> dict[str, object]:
    compiler = cxx or shutil.which("g++")
    if not compiler:
        return {
            "status": "env_blocker",
            "exit_code": 2,
            "error": "g++ compiler not found in PATH",
            "kernels": [],
        }

    if clean and out_dir.exists():
        shutil.rmtree(out_dir)

    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, object]] = []
    overall_ok = True

    for name, test_args in KERNEL_SPECS:
        src = KERNELS_DIR / f"{name}.cpp"
        exe = out_dir / name
        compile_cmd = [compiler, *CXXFLAGS, str(src), "-o", str(exe)]
        comp = subprocess.run(
            compile_cmd,
            cwd=KERNELS_DIR,
            capture_output=True,
            text=True,
            check=False,
        )
        entry: dict[str, object] = {
            "name": name,
            "source": str(src),
            "binary": str(exe),
            "compile_cmd": compile_cmd,
            "compile_exit": comp.returncode,
            "compile_stderr": comp.stderr.strip(),
        }
        if comp.returncode != 0:
            overall_ok = False
            entry["status"] = "compile_fail"
            results.append(entry)
            continue

        if run_tests:
            run_cmd = [str(exe), *test_args]
            proc = subprocess.run(
                run_cmd,
                cwd=KERNELS_DIR,
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
            entry["test_cmd"] = run_cmd
            entry["test_exit"] = proc.returncode
            entry["test_stdout"] = proc.stdout.strip()
            entry["test_stderr"] = proc.stderr.strip()
            if proc.returncode != 0:
                overall_ok = False
                entry["status"] = "test_fail"
            else:
                entry["status"] = "pass"
        else:
            entry["status"] = "built"
        results.append(entry)

    return {
        "status": "pass" if overall_ok else "fail",
        "exit_code": 0 if overall_ok else 1,
        "compiler": compiler,
        "out_dir": str(out_dir),
        "kernels": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Output directory for compiled kernel binaries",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run built-in self-checks on all compiled kernels",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean output directory before compiling",
    )
    parser.add_argument("--cxx", type=str, default=None, help="C++ compiler binary")
    parser.add_argument("--json", action="store_true", help="Print JSON summary")
    args = parser.parse_args(argv)

    report = build_and_test(
        out_dir=args.out_dir.resolve(),
        run_tests=args.test,
        clean=args.clean,
        cxx=args.cxx,
    )
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        if report["exit_code"] == 2:
            print(f"ENV_BLOCKER: {report['error']}", file=sys.stderr)
        else:
            for item in report["kernels"]:
                status = item["status"]
                print(f"[{status}] {item['name']} -> {item['binary']}")
                if item.get("compile_stderr"):
                    print(f"  compile stderr: {item['compile_stderr']}", file=sys.stderr)
                if item.get("test_stderr"):
                    print(f"  test stderr: {item['test_stderr']}", file=sys.stderr)
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
