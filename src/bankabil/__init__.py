from __future__ import annotations

import warnings

warnings.warn(
    "The 'bankabil' package is deprecated and forwards to 'inkreceipts'. Update imports to 'inkreceipts'.",
    DeprecationWarning,
    stacklevel=2,
)

from inkreceipts import *  # noqa: F401,F403
