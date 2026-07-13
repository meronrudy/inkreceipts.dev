from __future__ import annotations

import json
from pathlib import Path
from typing import Any


SCHEMA_DIR = Path(__file__).resolve().parent / "schemas"


def _load_schema(name: str) -> dict[str, Any]:
    return json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))


def receipt_schema() -> dict[str, Any]:
    return _load_schema("ink_receipt.v2.json")


def manifest_schema() -> dict[str, Any]:
    return _load_schema("ink_manifest.v2.json")


def policy_schema() -> dict[str, Any]:
    return _load_schema("ink_policy.v1.json")


def plugin_manifest_schema() -> dict[str, Any]:
    return _load_schema("ink_plugin_manifest.v1.json")


__all__ = ["manifest_schema", "plugin_manifest_schema", "policy_schema", "receipt_schema"]
