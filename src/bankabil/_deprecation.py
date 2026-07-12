from __future__ import annotations

import warnings

_warned = False


def warn_deprecated(*, stacklevel: int = 2) -> None:
    global _warned

    if _warned:
        return

    warnings.warn(
        "The 'bankabil' package is deprecated. Import from 'inkreceipts' instead.",
        DeprecationWarning,
        stacklevel=stacklevel,
    )
    _warned = True
