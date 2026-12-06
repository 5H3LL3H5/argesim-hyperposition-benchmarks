"""Mathematical model specification for lab 'messplanung'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'messplanung'
BOOK_SECTION = 'II.6, III.1, III.4'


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
    title='Experimental Measurement Planning & HyperTime Scheduling Laboratory',
    book_section=BOOK_SECTION,
    summary='Designs measurement schedules, C19R grid/band plans, and parallel DES/DEVS reproducibility checks using canonical argesim_benchmarks and nsa_devs.',
    field_archives=(),
    state_variables=('probes: finite measurement probes with quantization quantum q', 'scenarios: admissible vs undecidable trajectory sets under interval measurement bounds'),
    governing_equations=('Measurement indistinguishability: |y_a(t_i) - y_b(t_i)| <= q/2 across all sampled probes', 'Chronological adaptive sensor scheduling maximizing distinguishability within probe budget'),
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
