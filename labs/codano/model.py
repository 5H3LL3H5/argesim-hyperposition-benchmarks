"""Mathematical model specification for lab 'codano'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'codano'
BOOK_SECTION = 'III.8'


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
    title='CoDA-NO vs FNO/UNO Two-Field Exchange & Diffusion Pilot',
    book_section=BOOK_SECTION,
    summary='Compares FNO, UNO, and CoDA-NO on a 2-field coupled reaction-diffusion system with Dirichlet odd extension and counterfactual field transfer.',
    field_archives=(),
    state_variables=('u(t, x, y), v(t, x, y): two coupled concentration fields on [0, 1]^2 with Dirichlet zero boundaries', 'modal_amplitudes a_k(t), b_k(t): odd sine-Fourier modes k = 1..6'),
    governing_equations=('du/dt = D_u * Laplacian(u) + r * (v - u)', 'dv/dt = D_v * Laplacian(v) + r * (u - v)', 'Exact mode evolution: d/dt [a_k; b_k] = [[-r - D_u*mu_k, r], [r, -r - D_v*mu_k]] [a_k; b_k], mu_k = (kx^2 + ky^2)*pi^2'),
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
