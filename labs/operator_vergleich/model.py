"""Mathematical model specification for lab 'operator_vergleich'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'operator_vergleich'
BOOK_SECTION = 'III.8, III.9'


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
    title='Unified Operator Matrix Comparison Across ODE/PDE Benchmarks',
    book_section=BOOK_SECTION,
    summary='Cross-benchmark comparison of 7 transform kernels, windowing, linear responses, and event/force operators across C05-C19R and CP1/CP2.',
    field_archives=('Transfer_und_Vergleichsfelder.zip',),
    state_variables=('u_hist(t): causal padded history window of length S', 'coefficients: least-squares / SVD-projected operator weights in orthogonal basis'),
    governing_equations=('Causal window convolution: y_t = sum_{j=0}^{S-1} W_j * phi(u_{t-j})', 'SVD rank-truncated normal equation: (U_r^T G U_r) c = U_r^T b'),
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
