"""Mathematical model specification for lab 'kavitaet_vollgitter'."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'kavitaet_vollgitter'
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
    title='CP2 Full-Grid (257x257, Re=1000) QSS, Group-QSS & D2Q9 Laboratory',
    book_section=BOOK_SECTION,
    summary='Full 65,025-node vorticity and 594,441-population D2Q9 comparison over 350,000 ticks against Ghia benchmarks, Galerkin ROMs, and 14 operator models.',
    field_archives=('Kavitaet_Vollgitter_Felder.zip', 'Kavitaet_Referenz_und_Galerkinbasis.zip', 'Kavitaet_Operatorfelder_direkt.zip', 'Kavitaet_Operatorfelder_Korrektur.zip', 'Kavitaet_basis_direkt.zip', 'Kavitaet_basis_korrektur.zip'),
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
