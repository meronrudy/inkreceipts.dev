from __future__ import annotations

VERSION = "0.5.1"
DISPLAY_VERSION = "v0.5.1"


def core_version() -> str:
    return VERSION


def display_version() -> str:
    return DISPLAY_VERSION


__all__ = ["VERSION", "DISPLAY_VERSION", "core_version", "display_version"]
