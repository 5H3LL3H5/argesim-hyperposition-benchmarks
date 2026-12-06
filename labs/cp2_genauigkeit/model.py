"""Mathematical model specification for lab 'cp2_genauigkeit'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'cp2_genauigkeit'
BOOK_SECTION = 'III.5, III.8'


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
    title='CP2 Modal & Spectral Accuracy Verification Laboratory',
    book_section=BOOK_SECTION,
    summary='Verifies modal Fourier-cosine propagator accuracy on the 501-node string (truncation bound for mode 193), diode time-grid, and 257x257 Ghia profiles.',
    field_archives=(),
    state_variables=('a_n(t): modal coefficients (n=1..192) of vibrating string', 'u(x,y), v(x,y): 257x257 lid-driven cavity velocity profiles'),
    governing_equations=('Modal series: u(t, x) = sum_{n=1}^{M} a_n(t) * sqrt(2/L) * sin(n*pi*x/L), M=192', 'Excluded-mode truncation tail bound: ||P_{>M} g||_2 <= a_{M+1} for H^1-normalized pluck'),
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
