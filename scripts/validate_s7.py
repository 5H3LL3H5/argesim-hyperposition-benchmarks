"""Validate frozen evidence and replay S7 in an isolated output directory."""

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "docs/studies/135-fv-lbm-contract/s7-reference"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def verify_archive():
    expected = json.loads((ROOT / "scripts/s7_archive_hashes.json").read_text())
    actual = {
        p.relative_to(ARCHIVE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in ARCHIVE.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    if actual != expected:
        raise ValueError("Frozen S7 archive inventory or bytes changed")
    return len(actual)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--historical", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    if out == ROOT or ROOT in out.parents:
        raise ValueError("Receipts must be outside the checkout")
    out.mkdir(parents=True, exist_ok=True)
    count = verify_archive()
    import numpy as np
    import scipy

    environment = io.StringIO()
    with contextlib.redirect_stdout(environment):
        np.show_config()
        scipy.show_config()
    try:
        from threadpoolctl import threadpool_info

        pools = threadpool_info()
    except ImportError:
        pools = "NOT VERIFIED: threadpoolctl unavailable"
    metadata = {
        "commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "dirty": bool(
            subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)
        ),
        "python": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "threadpools": pools,
        "build_configuration": environment.getvalue(),
        "archive_files": count,
        "historical": args.historical,
    }
    metadata["packages"] = subprocess.check_output(
        [sys.executable, "-m", "pip", "freeze"], text=True
    )
    metadata["loaded_library_hashes"] = (
        {
            item["filepath"]: hashlib.sha256(
                Path(item["filepath"]).read_bytes()
            ).hexdigest()
            for item in pools
            if isinstance(item, dict) and Path(item["filepath"]).is_file()
        }
        if isinstance(pools, list)
        else {}
    )
    metadata["source_sha256"] = hashlib.sha256(
        (ROOT / "argesim_benchmarks/experiments/s7_reference.py").read_bytes()
    ).hexdigest()
    (out / "environment.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=True) + "\n"
    )
    with tempfile.TemporaryDirectory(prefix="s7-replay-") as tmp:
        copy = Path(tmp) / "archive"
        shutil.copytree(ARCHIVE, copy)
        sys.path.insert(0, str(copy))
        source = (
            copy / "s7_reference.py"
            if args.historical
            else ROOT / "argesim_benchmarks/experiments/s7_reference.py"
        )
        runtime = load("s7_reference", source)
        validation = load("s7_validation", copy / "run_validation.py")
        test_status = validation.main()
        comparison = load("compare_baselines", copy / "compare_baselines.py")
        with contextlib.redirect_stdout(io.StringIO()):
            comparison.main()
        data = json.loads((copy / "results/baseline_comparison.json").read_text())
        rows = data["rows"]
        # Observe historical and corrected candidates without changing solver outputs.
        observed = []
        active_problem = {}
        original_solve = runtime._nonlinear_solve
        original_minimize = runtime.minimize

        def observe_solve(problem, maxiter):
            active_problem["problem"] = problem
            return original_solve(problem, maxiter)

        def observe_minimize(*args, **kwargs):
            answer = original_minimize(*args, **kwargs)
            problem = active_problem["problem"]
            entry = {
                "method": kwargs.get("method"),
                "status": int(answer.status),
                "success": bool(answer.success),
                "message": str(answer.message),
                "iterations": int(answer.nit),
                "coordinates": answer.x.tolist(),
            }
            if np.all(np.isfinite(answer.x)):
                values, gradients, labels = problem.constraints(answer.x)
                entry.update(
                    constraint_values=values.tolist(),
                    constraint_gradients=gradients.tolist(),
                    constraint_labels=labels,
                    objective_gradient=problem.grad_hess(answer.x)[0].tolist(),
                )
                try:
                    entry["certificate"] = runtime._certificate(problem, answer.x)
                except (ArithmeticError, ValueError, RuntimeError) as error:
                    entry["certificate_error"] = str(error)
            observed.append(entry)
            return answer

        runtime._nonlinear_solve = observe_solve
        runtime.minimize = observe_minimize
        diagnostics = []
        for case in comparison.cases(runtime.D27):
            if case["id"] not in {"D3Q27-03", "D3Q27-07"}:
                continue
            observed.clear()
            result = runtime.reconstruct(
                runtime.D27,
                case["f"],
                case["target"],
                eps=case["eps"],
                entropy_budget=0.0,
            )
            diagnostics.append(
                {
                    "case": case["id"],
                    "f": case["f"].tolist(),
                    "target": case["target"].tolist(),
                    "eps": case["eps"],
                    "status": result.status,
                    "reason": result.reason,
                    "diagnostics": result.diagnostics,
                    "observed_candidates": list(observed),
                }
            )
        (out / "recovery.json").write_text(
            json.dumps(diagnostics, indent=2, ensure_ascii=True) + "\n"
        )
        shutil.copytree(copy / "results", out / "results", dirs_exist_ok=True)
        summary = {
            "tests_exit": test_status,
            "combinations": len(rows),
            "baseline": sum(r["status"] == "BASELINE" for r in rows),
            "optimal": sum(r["status"].startswith("OPTIMAL") for r in rows),
            "fallbacks": sum(r["status"] == "FALLBACK" for r in rows),
        }
        (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(json.dumps(summary))
        return int(
            test_status != 0
            or len(rows) != 160
            or summary["baseline"] != 32
            or summary["optimal"] != 128
        )


if __name__ == "__main__":
    raise SystemExit(main())
