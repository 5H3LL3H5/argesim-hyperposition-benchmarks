"""Mathematical model specification for lab 'fno_transfer'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'fno_transfer'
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
    title='Cross-Benchmark Operator Transfer & Hybrid Event Laboratory',
    book_section=BOOK_SECTION,
    summary='Tests Fourier-layer and linear operator transfer across C05, C07, C09, C13, C15, and CP1 including hybrid event crossing sensitivity.',
    field_archives=('Transfer_und_Vergleichsfelder.zip',),
    state_variables=('u(t): hybrid/linear benchmark state trajectories across C05, C07, C09, C13, C15, CP1', 'catalog: 28 ARGESIM benchmark task records across 24 benchmark families'),
    governing_equations=('Linear state-space transfer: x_{k+1} = expm(A*dt) x_k + B_d u_k', 'Causal sliding-window Fourier convolution preserving step-response causality'),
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
