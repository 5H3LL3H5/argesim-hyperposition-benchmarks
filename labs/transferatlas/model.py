"""Mathematical model specification for lab 'transferatlas'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'transferatlas'
BOOK_SECTION = 'III.3, III.8, III.12'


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
    title='Transfer Atlas Across ARGESIM C01-C22, Dining Philosophers & Spectral Kernels',
    book_section=BOOK_SECTION,
    summary='Maps transferability across the full ARGESIM catalog, C04/C10 discrete-event philosopher networks, spectral kernel capacity, and training-time budgets.',
    field_archives=('Transfer_und_Vergleichsfelder.zip',),
    state_variables=('catalog_matrix: cross-benchmark transfer outcomes across C01-C22, C17R, C19R, CP1, CP2', 'philosopher_locks: C04/C10 discrete-event deadlock/atomic resource states'),
    governing_equations=('LP-dual certificate: feasible dual price vector certifying source-rate goal bounds', 'Dining philosophers liveness invariant under atomic vs unprotected fork acquisition'),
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
