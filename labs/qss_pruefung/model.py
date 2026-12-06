"""Mathematical model specification for lab 'qss_pruefung'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'qss_pruefung'
BOOK_SECTION = 'II.7, II.8, III.2, III.3'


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
    title='QSS1-4, LIQSS, eLIQSS, CheQSS & Contact Replay Audit Laboratory',
    book_section=BOOK_SECTION,
    summary='Audits 1,513 QSS/RK23 configurations across baseline, extension, and selection suites, verifying contact root-bracketing and replay checksums.',
    field_archives=(),
    state_variables=('x_i(t), q_i(t): continuous and quantized polynomial state trajectories', 'contact_events: zero-crossings and tangency brackets of event indicators'),
    governing_equations=('QSSk update rule: |x_i(t) - q_i(t)| <= Delta_i until next quantization event', 'Contact tangency root preservation without false sign-change misses'),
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
