from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Mapping

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from .utils import _b64decode, _b64encode, _bankabil_home, _json_dumps, _now_ms, _sha256_hex


def default_key_path() -> Path:
    return _bankabil_home() / "developer-key.json"


def _key_id_from_public_key(public_key_bytes: bytes) -> str:
    return f"dev-{_sha256_hex(public_key_bytes)[:16]}"


def load_or_create_key(key_path: str | Path | None = None) -> dict[str, str]:
    target = Path(key_path) if key_path else default_key_path()

    if target.exists():
        return json.loads(target.read_text(encoding="utf-8"))

    target.parent.mkdir(parents=True, exist_ok=True)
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
    record = {
        "algorithm": "Ed25519",
        "key_id": _key_id_from_public_key(public_key_bytes),
        "created_at": str(_now_ms()),
        "private_key": _b64encode(private_key_bytes),
        "public_key": _b64encode(public_key_bytes),
    }
    target.write_text(_json_dumps(record) + "\n", encoding="utf-8")
    os.chmod(target, 0o600)
    return record


def sign_payload(
    payload_bytes: bytes,
    key_path: str | Path | None = None,
    signed_at: int | None = None,
) -> dict[str, str]:
    key_record = load_or_create_key(key_path)
    private_key = Ed25519PrivateKey.from_private_bytes(_b64decode(key_record["private_key"]))
    signature = private_key.sign(payload_bytes)
    return {
        "algorithm": "Ed25519",
        "key_id": key_record["key_id"],
        "public_key": key_record["public_key"],
        "receipt_sha256": _sha256_hex(payload_bytes),
        "signed_at": str(signed_at or _now_ms()),
        "signature": _b64encode(signature),
    }


def verify_signed_payload(payload_bytes: bytes, sidecar: Mapping[str, Any]) -> None:
    algorithm = str(sidecar.get("algorithm", ""))
    if algorithm != "Ed25519":
        raise ValueError(f"Unsupported signing algorithm {algorithm!r}; expected 'Ed25519'.")

    public_key_value = str(sidecar.get("public_key", ""))
    signature_value = str(sidecar.get("signature", ""))

    if not public_key_value or not signature_value:
        raise ValueError("Signature sidecar is missing public_key or signature.")

    public_key = Ed25519PublicKey.from_public_bytes(_b64decode(public_key_value))
    public_key.verify(_b64decode(signature_value), payload_bytes)
