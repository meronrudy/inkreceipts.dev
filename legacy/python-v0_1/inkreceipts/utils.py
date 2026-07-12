from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import re
import time
from typing import Any


def _now_ms() -> int:
    return int(time.time() * 1000)


def _slug(value: str) -> str:
    text = value.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text or "receipt"


def _rust_string(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _enum_from_string(enum_type: Any, value: Any) -> Any:
    if isinstance(value, enum_type):
        return value

    if value is None:
        raise ValueError(f"Expected {enum_type.__name__}, got None")

    raw = str(value).strip()

    for item in enum_type:
        if raw == item.value or raw == item.name:
            return item
        if raw.lower() == item.value.lower():
            return item
        if raw.upper() == item.name:
            return item

    normalized = raw.replace("-", "_").replace(" ", "_").upper()
    for item in enum_type:
        if normalized == item.name:
            return item

    raise ValueError(
        f"Unknown {enum_type.__name__}: {value!r}. "
        f"Allowed: {', '.join(item.value for item in enum_type)}"
    )


def _receipt_id(prefix: str = "Receipt") -> str:
    return f"{prefix}_{_now_ms()}"


def _json_dumps(data: Any) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)


def _stable_json_bytes(data: Any) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def _bankabil_home() -> Path:
    return Path.home() / ".bankabil"


def _short_digest(value: str, width: int = 12) -> str:
    return value[:width] if value else ""


def sanitize_rust_identifier(value: str) -> str:
    text = re.sub(r"[^A-Za-z0-9_]", "_", value.strip())
    if not text:
        text = "Receipt"
    if not re.match(r"^[A-Za-z_]", text):
        text = "_" + text
    return text
