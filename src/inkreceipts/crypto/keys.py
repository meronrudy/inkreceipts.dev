from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ..constants import DEFAULT_KEY_FILENAME, DEFAULT_SIGNING_PURPOSE, DEVELOPMENT_KEY_LABEL
from ..models.enums import TrustLevel


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def default_key_dir() -> Path:
    return Path.home() / ".inkreceipts" / "keys"


def default_key_path() -> Path:
    return default_key_dir() / DEFAULT_KEY_FILENAME


def generate_key_record(*, organization_id: str = "local-development", environment: str = "development") -> dict[str, Any]:
    private_key = Ed25519PrivateKey.generate()
    private_key_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_key_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    key_id = f"ink:key:{organization_id}:{environment}:{_b64encode(public_key_bytes)[:12].lower()}"
    return {
        "label": DEVELOPMENT_KEY_LABEL,
        "algorithm": "Ed25519",
        "key_id": key_id,
        "organization_id": organization_id,
        "environment": environment,
        "purpose": DEFAULT_SIGNING_PURPOSE,
        "trust_level": TrustLevel.DEVELOPMENT.value,
        "private_key": _b64encode(private_key_bytes),
        "public_key": _b64encode(public_key_bytes),
    }


def load_key_record(path: str | Path | None = None) -> dict[str, Any]:
    target = Path(path) if path else default_key_path()
    return json.loads(target.read_text(encoding="utf-8"))


def write_key_record(record: dict[str, Any], path: str | Path | None = None) -> Path:
    target = Path(path) if path else default_key_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.chmod(target, 0o600)
    return target


def ensure_key_record(path: str | Path | None = None) -> tuple[dict[str, Any], Path]:
    target = Path(path) if path else default_key_path()
    if target.exists():
        return load_key_record(target), target
    record = generate_key_record()
    return record, write_key_record(record, target)


__all__ = ["_b64decode", "_b64encode", "default_key_dir", "default_key_path", "ensure_key_record", "generate_key_record", "load_key_record", "write_key_record"]
