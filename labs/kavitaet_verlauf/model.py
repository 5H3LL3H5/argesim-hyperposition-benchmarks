"""Mathematical model specification for lab 'kavitaet_verlauf'."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'kavitaet_verlauf'
BOOK_SECTION = 'III.5, III.9'


@dataclass(frozen=True)
class LabModelSpec:
    lab_id: str
    title: str
    book_section: str
    summary: str
    field_archives: tuple[str, ...]


MODEL_SPEC = LabModelSpec(
    lab_id=LAB_ID,
    title='CP2 Full-Grid (257x257) Startup Trajectory & POD-Blending Laboratory',
    book_section=BOOK_SECTION,
    summary='Evaluates closed-loop POD stepper, direct vs correction transform operators, and error-guarded blending across dense startup and nonforecast cavity ticks.',
    field_archives=(),
)


def load_config() -> dict[str, object]:
    """Load the deterministic lab configuration."""
    return json.loads((LAB_DIR / "config" / "lab_config.json").read_text(encoding="ascii"))


def describe_model() -> dict[str, object]:
    """Return a JSON-serializable model descriptor."""
    return {
        "lab_id": MODEL_SPEC.lab_id,
        "title": MODEL_SPEC.title,
        "book_section": MODEL_SPEC.book_section,
        "summary": MODEL_SPEC.summary,
        "field_archives": list(MODEL_SPEC.field_archives),
        "config": load_config(),
    }
