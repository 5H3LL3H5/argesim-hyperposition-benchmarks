"""Mathematical model specification for lab 'revisionspruefung'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'revisionspruefung'
BOOK_SECTION = 'II.4, II.5, III.1-III.4'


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
    title='Revision Audit, C05 Static Quanta, C21 DAE & Transport Consistency Lab',
    book_section=BOOK_SECTION,
    summary='Audits C05 LIQSS-BDF static quantum sweeps, C21 DAE index-1 references, C19R boundary projection bands, and 57-method Dolan-More proof-sheet checks.',
    field_archives=('Transfer_und_Vergleichsfelder.zip',),
    state_variables=('c(t, x, y): C19R groundwater transport concentration field', 't_events: C05 static-quantum transition sequence [t_1, t_2, t_3]'),
    governing_equations=('C19R advection-dispersion PDE with TVD/minmod slope limiter and RK4 time integration', 'C05 switching hysteresis thresholds y_1 in {2.5, 5.8} across static LIQSS-BDF sweeps'),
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
