"""Mathematical model specification for lab 'kavitaet_kleingitter'."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'kavitaet_kleingitter'
BOOK_SECTION = 'II.7, II.8, III.5'


@dataclass(frozen=True)
class LabModelSpec:
    lab_id: str
    title: str
    book_section: str
    summary: str
    field_archives: tuple[str, ...]


MODEL_SPEC = LabModelSpec(
    lab_id=LAB_ID,
    title='CP2 Cavity Small-Grid (9x9 & 17x17) QSS vs Classical Matrix',
    book_section=BOOK_SECTION,
    summary='Systematic evaluation of 19 quantized-state methods and 9 classical ODE solvers plus IDAS DAE on 9x9 and 17x17 lid-driven cavity vorticity/D2Q9 systems.',
    field_archives=('Kavitaet_Kleingitter_Felder.zip',),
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
