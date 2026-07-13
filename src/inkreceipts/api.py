from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import _core


def _to_json_text(value: dict[str, Any] | list[Any] | str | bytes | Path) -> str:
    if isinstance(value, Path):
        return value.read_text(encoding="utf-8")
    if isinstance(value, bytes):
        return value.decode("utf-8")
    if isinstance(value, str):
        path = Path(value)
        if path.exists():
            return path.read_text(encoding="utf-8")
        return value
    return json.dumps(value)


def _from_json_text(value: str) -> dict[str, Any]:
    return json.loads(value)


def demo(*, out: str | Path | None = None) -> dict[str, Any]:
    out_dir = str(out) if out is not None else None
    return _from_json_text(_core.demo(out_dir))


def gate(request: dict[str, Any] | str | bytes | Path, *, out: str | Path | None = None) -> dict[str, Any]:
    out_dir = str(out) if out is not None else None
    return _from_json_text(_core.gate(_to_json_text(request), out_dir))


def verify(receipt: dict[str, Any] | str | bytes | Path) -> dict[str, Any]:
    return _from_json_text(_core.verify(_to_json_text(receipt)))


def compare(left: dict[str, Any] | str | bytes | Path, right: dict[str, Any] | str | bytes | Path) -> dict[str, Any]:
    return _from_json_text(_core.compare(_to_json_text(left), _to_json_text(right)))


def doctor() -> dict[str, Any]:
    return _from_json_text(_core.doctor())


__all__ = ["compare", "demo", "doctor", "gate", "verify"]
