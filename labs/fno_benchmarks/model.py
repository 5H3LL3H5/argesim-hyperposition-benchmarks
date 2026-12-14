"""Mathematical model specification for lab 'fno_benchmarks'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'fno_benchmarks'
BOOK_SECTION = 'III.4, III.7, III.8'


@dataclass(frozen=True)
class LabModelSpec:
    lab_id: str
    title: str
    book_section: str
    summary: str
    field_archives: tuple[str, ...]
    state_variables: tuple[str, ...] = field(default_factory=tuple)
    governing_equations: tuple[str, ...] = field(default_factory=tuple)


MODEL_SPEC = LabModelSpec(
    lab_id=LAB_ID,
    title='Neural Operator Benchmarks on C18 & C19R',
    book_section=BOOK_SECTION,
    summary='Evaluates FNO, linear, and projection surrogates on synthetic C18 identification traces and C19R groundwater advection-dispersion.',
    field_archives=('Transfer_und_Vergleichsfelder.zip',),
    state_variables=(
        'u[k], y[k]: dimensionless C18 synthetic input and output at 100 Hz (2000 samples per sequence)',
        'c(t, x, y): C19R groundwater solute concentration field on finite-volume grid',
    ),
    governing_equations=(
        'C18 ARX baseline: y_k = a1*y_{k-1} + a2*y_{k-2} + b0*u_k + b1*u_{k-1}, k >= 2',
        'Causal Fourier window operator over WINDOW=64 samples with DC and MODES=12 positive frequencies and ridge=5e-4',
    ),
)


def load_config() -> dict[str, object]:
    """Load the deterministic lab configuration."""
    return json.loads((LAB_DIR / "config" / "lab_config.json").read_text(encoding="ascii"))


def describe_model() -> dict[str, object]:
    """Return a JSON-serializable model descriptor including equations and tolerances."""
    cfg = load_config()
    return {
        "lab_id": MODEL_SPEC.lab_id,
        "title": MODEL_SPEC.title,
        "book_section": MODEL_SPEC.book_section,
        "summary": MODEL_SPEC.summary,
        "field_archives": list(MODEL_SPEC.field_archives),
        "state_variables": list(MODEL_SPEC.state_variables),
        "governing_equations": list(MODEL_SPEC.governing_equations),
        "parameters": dict(cfg.get("parameters") or {}),
        "tolerances": dict(cfg.get("tolerances") or {}),
        "config": cfg,
    }
