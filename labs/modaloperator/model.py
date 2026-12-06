"""Mathematical model specification for lab 'modaloperator'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'modaloperator'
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
    title='Modal, Generator & Strang-Split Physics-Structured Operator Laboratory',
    book_section=BOOK_SECTION,
    summary='Compares Modal24, Strang-R24, and Generator3 physics-structured operators against FNO, UNO, and CoDA-NO on 2-field PDEs under OOD modes and noise.',
    field_archives=(),
    state_variables=('u(t, x, y), v(t, x, y): two coupled reaction-diffusion fields on [0, 1]^2', 'blocks in R^{6x2x2}: exact 2x2 modal coupling operators across 6 spectral bands'),
    governing_equations=('du/dt = D_u * Laplacian(u) + r * (v - u), dv/dt = D_v * Laplacian(v) + r * (u - v)', 'Discrete odd sine transform diagonalization: eigenvalues lambda_k = -(kx^2 + ky^2)*pi^2', 'C++20 D2Q5 coupled verification kernel in impl.cpp'),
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
