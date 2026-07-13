from __future__ import annotations

import json
from typing import Any

from .. import _core


def _json_default(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", by_alias=True)
    if hasattr(value, "value"):
        return value.value
    raise TypeError(f"unsupported canonical JSON value: {type(value)!r}")


def _json_text(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=_json_default)


def canonicalize(data: Any) -> bytes:
    return _core.canonicalize(_json_text(data))


def payload_digest(data: Any) -> str:
    return _core.payload_digest(_json_text(data))
