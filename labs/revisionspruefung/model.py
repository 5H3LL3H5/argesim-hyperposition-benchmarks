"""Mathematical model specification for lab 'revisionspruefung'."""

from __future__ import annotations

from dataclasses import dataclass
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


MODEL_SPEC = LabModelSpec(
    lab_id=LAB_ID,
    title='Revision Audit, C05 Static Quanta, C21 DAE & Transport Consistency Lab',
    book_section=BOOK_SECTION,
    summary='Audits C05 LIQSS-BDF static quantum sweeps, C21 DAE index-1 references, C19R boundary projection bands, and 57-method Dolan-More proof-sheet checks.',
    field_archives=('Transfer_und_Vergleichsfelder.zip',),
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
