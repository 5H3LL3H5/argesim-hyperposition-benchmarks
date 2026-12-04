"""Alle ausf\u00fchrbaren Lehrrechnungen dieser Ausgabe, ohne Installation von Python-Paketen."""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
examples = sorted((root / "beispiele").glob("*.py"))


def _resolve_lab_script(name: str) -> Path:
    zip_path = root / "rechenlabor" / name
    if zip_path.is_file():
        return zip_path
    local_path = root / name
    if local_path.is_file():
        return local_path
    if name == "revisionspruefung/taktkalender.py":
        alt = root.parents[1] / "revisionspruefung" / "experiments" / "taktkalender.py"
        if alt.is_file():
            return alt
    return zip_path


labs = [
    _resolve_lab_script(name)
    for name in (
        "kapitelproben.py",
        "kapitelvergleich.py",
        "methodenlabor.py",
        "rk4_vertrag.py",
        "auditproben.py",
        "grundlagen.py",
        "revisionspruefung/taktkalender.py",
    )
]


def main():
    if not __debug__:
        raise SystemExit("Python ohne die Option -O aufrufen, damit die Assertions aktiv sind.")
    for script in examples + labs:
        try:
            label = script.relative_to(root)
        except ValueError:
            label = script.name
        print(f"\n{label}", flush=True)
        subprocess.run([sys.executable, "-B", "-S", str(script)], cwd=script.parent, check=True)
    print(f"\n{len(examples)+len(labs)} Python-Pruefprogramme bestanden. "
          "Der C++20-Test wird separat \u00fcbersetzt.")


if __name__ == "__main__":
    main()
