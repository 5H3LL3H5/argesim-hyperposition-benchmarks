"""Mathematical model specification for lab 'transferatlas'."""

from __future__ import annotations

from dataclasses import dataclass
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


MODEL_SPEC = LabModelSpec(
    lab_id=LAB_ID,
    title='Transfer Atlas Across ARGESIM C01-C22, Dining Philosophers & Spectral Kernels',
    book_section=BOOK_SECTION,
    summary='Maps transferability across the full ARGESIM catalog, C04/C10 discrete-event philosopher networks, spectral kernel capacity, and training-time budgets.',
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
