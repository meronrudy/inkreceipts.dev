from __future__ import annotations

import json
from hashlib import sha256
from typing import Any


def canonicalize(data: Any) -> bytes:
    return json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")


def payload_digest(data: Any) -> str:
    return sha256(canonicalize(data)).hexdigest()
