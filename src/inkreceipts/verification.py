from __future__ import annotations

from pathlib import Path

from ._verification.chain import verify_chain, verify_chain_path
from ._verification.single import (
    load_receipt,
    validate,
    verify,
    verify_bytes,
    verify_path,
    verify_receipt,
    verify_string,
)
from .models import VerificationReport


def verify_batch(path: str | Path) -> list[tuple[Path, VerificationReport]]:
    target = Path(path)
    files = [target] if target.is_file() else sorted(target.glob("*.json"))
    return [(file_path, verify_path(file_path)) for file_path in files if not file_path.name.endswith(".sig.json")]


__all__ = [
    "load_receipt",
    "validate",
    "verify",
    "verify_batch",
    "verify_bytes",
    "verify_chain",
    "verify_chain_path",
    "verify_path",
    "verify_receipt",
    "verify_string",
]
