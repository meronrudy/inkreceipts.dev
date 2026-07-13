from __future__ import annotations

from .api import compare, demo, doctor, gate, verify
from .version import DISPLAY_VERSION, VERSION
from . import legacy

__version__ = VERSION

__all__ = [
    "DISPLAY_VERSION",
    "__version__",
    "compare",
    "demo",
    "doctor",
    "gate",
    "legacy",
    "verify",
]
