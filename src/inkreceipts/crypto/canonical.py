from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from hashlib import sha256
from typing import Any


def _canonicalize_number(value: float) -> str:
    if not math.isfinite(value):
        raise ValueError("canonical JSON does not support NaN or infinity")
    if value == 0 or value == -0.0:
        return "0"
    if value.is_integer():
        return str(int(value))
    text = repr(value)
    if "e" not in text and "E" not in text:
        return text
    mantissa, exponent = text.lower().split("e", maxsplit=1)
    sign = ""
    if exponent.startswith("-"):
        sign = "-"
        exponent = exponent[1:]
    elif exponent.startswith("+"):
        exponent = exponent[1:]
    exponent = exponent.lstrip("0") or "0"
    return f"{mantissa}e{sign}{exponent}"


def _canonicalize(value: Any) -> str:
    if value is None or isinstance(value, bool) or isinstance(value, int):
        return json.dumps(value, ensure_ascii=False, allow_nan=False)
    if isinstance(value, float):
        return _canonicalize_number(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False, allow_nan=False)
    if isinstance(value, Mapping):
        items = []
        for key in sorted(value):
            items.append(f"{json.dumps(str(key), ensure_ascii=False, allow_nan=False)}:{_canonicalize(value[key])}")
        return "{" + ",".join(items) + "}"
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return "[" + ",".join(_canonicalize(item) for item in value) + "]"
    raise TypeError(f"unsupported canonical JSON value: {type(value)!r}")


def canonicalize(data: Any) -> bytes:
    return _canonicalize(data).encode("utf-8")


def payload_digest(data: Any) -> str:
    return sha256(canonicalize(data)).hexdigest()
