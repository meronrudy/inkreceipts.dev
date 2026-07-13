from __future__ import annotations

VERSION = "0.6.0"
DISPLAY_VERSION = "v0.6.0"


def core_version() -> str:
    return VERSION


def display_version() -> str:
    return DISPLAY_VERSION


__all__ = ["VERSION", "DISPLAY_VERSION", "core_version", "display_version"]
