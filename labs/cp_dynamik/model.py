"""Mathematical model specification for lab 'cp_dynamik'."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'cp_dynamik'
BOOK_SECTION = 'III.6, III.8'


@dataclass(frozen=True)
class LabModelSpec:
    lab_id: str
    title: str
    book_section: str
    summary: str
    field_archives: tuple[str, ...]


MODEL_SPEC = LabModelSpec(
    lab_id=LAB_ID,
    title='CP1/B & CP2/2 Dynamical Transform-Kernel Laboratory',
    book_section=BOOK_SECTION,
    summary='Compares 7 integral-transform kernel readouts (Fourier, Laplace, Wavelet, Hankel, 1D Radon, Wavelet-Laplace, Fourier-Mellin) with POD and RBF/Volterra models on CP1/B predator-prey trajectories and CP2/2 piecewise-constant lid drives.',
    field_archives=('CP_Dynamikfelder.zip',),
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
