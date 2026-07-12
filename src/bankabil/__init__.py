from __future__ import annotations

import importlib
from typing import Any

from ._deprecation import warn_deprecated

_INKRECEIPTS = None


def _sdk_module():
    global _INKRECEIPTS
    if _INKRECEIPTS is None:
        _INKRECEIPTS = importlib.import_module("inkreceipts")
    return _INKRECEIPTS


def _warn_once() -> None:
    warn_deprecated(stacklevel=3)


__all__ = list(getattr(_sdk_module(), "__all__", []))


def __getattr__(name: str) -> Any:
    _warn_once()
    try:
        return getattr(_sdk_module(), name)
    except AttributeError as exc:
        raise AttributeError(f"module 'bankabil' has no attribute {name!r}") from exc


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(dir(_sdk_module())))
