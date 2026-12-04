"""Reproducible figure entrypoint for lab 'kavitaet_kleingitter'."""

from __future__ import annotations

import importlib.util
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def generate(output_dir: Path | None = None) -> dict[str, object]:
    """Check plotting availability and existing figure generator scripts."""
    has_mpl = importlib.util.find_spec("matplotlib") is not None
    out = output_dir or (LAB_DIR / "figures")
    scripts = sorted(p.name for p in (LAB_DIR / "figures").glob("*.py") if p.name != "__init__.py")
    return {
        "lab_id": 'kavitaet_kleingitter',
        "matplotlib_available": has_mpl,
        "output_dir": str(out),
        "figure_scripts": scripts,
    }


if __name__ == "__main__":
    import json

    print(json.dumps(generate(), indent=2))
