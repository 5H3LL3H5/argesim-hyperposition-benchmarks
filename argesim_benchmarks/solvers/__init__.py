"""Numerical solver backends used by continuous ARGESIM models."""

import importlib
import importlib.util

from .advanced_qss import (
    Jacobian,
    cheqss,
    cheqss1,
    cheqss2,
    cheqss3,
    eliqss,
    eliqss1,
    eliqss2,
    eliqss3,
    eqss,
    eqss1,
    eqss2,
    eqss3,
    liqss,
    liqss1,
    liqss2,
    liqss3,
    mliqss,
    mliqss1,
    mliqss2,
    mliqss3,
    qss3,
    qss4,
)
from .backward_qss import bqss1
from .dae import rattle_circle_step, solve_rattle_pendulum
from .embedded23 import esdirk32, rk23
from .explicit import euler, rk4, rk45
from .mixed_qss import liqss_bdf, liqssbdf
from .qss import cqss, cqss1, qss1, qss2
from .roots import EventBracket, brent_bracketed, brentq

_OPTIONAL_SUBPACKAGES = ("sciml", "control")


def __getattr__(name: str) -> object:
    if name in _OPTIONAL_SUBPACKAGES:
        fullname = f"{__name__}.{name}"
        if importlib.util.find_spec(fullname) is None:
            raise AttributeError(
                f"optional solver subpackage {fullname!r} is not installed"
            )
        return importlib.import_module(fullname)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    available = [
        name
        for name in _OPTIONAL_SUBPACKAGES
        if importlib.util.find_spec(f"{__name__}.{name}") is not None
    ]
    return sorted({*__all__, *available})


__all__ = [
    "EventBracket",
    "Jacobian",
    "bqss1",
    "brent_bracketed",
    "brentq",
    "cheqss",
    "cheqss1",
    "cheqss2",
    "cheqss3",
    "cqss",
    "cqss1",
    "eliqss",
    "eliqss1",
    "eliqss2",
    "eliqss3",
    "eqss",
    "eqss1",
    "eqss2",
    "eqss3",
    "esdirk32",
    "euler",
    "liqss",
    "liqss1",
    "liqss2",
    "liqss3",
    "liqss_bdf",
    "liqssbdf",
    "mliqss",
    "mliqss1",
    "mliqss2",
    "mliqss3",
    "qss1",
    "qss2",
    "qss3",
    "qss4",
    "rattle_circle_step",
    "rk4",
    "rk23",
    "rk45",
    "solve_rattle_pendulum",
]
