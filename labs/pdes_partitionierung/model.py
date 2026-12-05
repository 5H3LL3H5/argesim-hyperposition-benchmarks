"""Mathematical model specification for lab 'pdes_partitionierung'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'pdes_partitionierung'
BOOK_SECTION = 'II.10, II.12, III.6'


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
    title='PDES Partitioning, Lookahead & OpenMP/MPI Cavity Scaling Laboratory',
    book_section=BOOK_SECTION,
    summary='Verifies C19R conservative vs optimistic Time Warp scaling, Karp-Flatt serial fraction f_e, Group-QSS3/4 prefix traces, and 257x257 D2Q9 parity.',
    field_archives=(),
    state_variables=('omega(t, x, y): 2D vorticity field on 257x257 grid partitioned into AoS/SoA blocks', 'q(t), x(t): QSS3/4 Taylor polynomials per state variable'),
    governing_equations=('QSS3/4 quantized state integration on partitioned 2D vorticity transport', 'Discrete Poisson streamfunction residual: ||-Laplacian(psi) - omega||_inf <= 1e-10', 'Karp-Flatt serial fraction: f_e = (p*T(p) - T(1)) / ((p - 1)*T(1))'),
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
