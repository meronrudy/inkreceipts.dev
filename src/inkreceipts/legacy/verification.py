from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from . import _core
from .models import ChainVerificationReport, InkReceipt, VerificationReport
from .utils import path_exists


def _json_default(value: Any) -> Any:
    if isinstance(value, InkReceipt):
        return value.to_json()
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", by_alias=True)
    if hasattr(value, "value"):
        return value.value
    raise TypeError(f"unsupported verification target: {type(value).__name__}")


def _json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=_json_default)


def load_receipt(path: str | Path) -> InkReceipt | dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "from" in data and "to" in data and "command" in data and "actor" not in data:
        return data
    return InkReceipt.model_validate(data)


def verify_string(receipt_json: str, signature_json: str | None = None, *, mode: str = "strict") -> VerificationReport:
    return VerificationReport.model_validate_json(_core.verify_receipt(receipt_json, mode, signature_json))


def verify_bytes(receipt_bytes: bytes, signature_bytes: bytes | None = None, *, mode: str = "strict") -> VerificationReport:
    signature_json = signature_bytes.decode("utf-8") if signature_bytes else None
    return verify_string(receipt_bytes.decode("utf-8"), signature_json=signature_json, mode=mode)


def verify_path(path: str | Path, *, mode: str = "strict") -> VerificationReport:
    target = Path(path)
    receipt_json = target.read_text(encoding="utf-8")
    signature_json = None
    if mode == "legacy":
        signature_path = target.with_name(f"{target.stem}.sig.json")
        if signature_path.exists():
            signature_json = signature_path.read_text(encoding="utf-8")
    return verify_string(receipt_json, signature_json=signature_json, mode=mode)


def verify(target: Any, signature: Any = None, *, mode: str = "strict") -> VerificationReport:
    if isinstance(target, InkReceipt):
        return verify_string(target.to_json_str(), signature_json=signature if isinstance(signature, str) else None, mode=mode)
    if isinstance(target, bytes):
        return verify_bytes(target, signature_bytes=signature if isinstance(signature, bytes) else None, mode=mode)
    if isinstance(target, Path):
        return verify_path(target, mode=mode)
    if isinstance(target, str):
        if target == "-":
            return verify_string(sys.stdin.read(), signature_json=signature if isinstance(signature, str) else None, mode=mode)
        path = Path(target)
        if path_exists(path):
            return verify_path(path, mode=mode)
        return verify_string(target, signature_json=signature if isinstance(signature, str) else None, mode=mode)
    if isinstance(target, dict):
        return verify_string(_json_text(target), signature_json=signature if isinstance(signature, str) else None, mode=mode)
    raise TypeError(f"Unsupported verification target: {type(target).__name__}")


def verify_receipt(receipt: InkReceipt, *, mode: str = "strict") -> VerificationReport:
    return verify_string(receipt.to_json_str(), mode=mode)


def _chain_json(target: Any) -> str:
    if isinstance(target, list):
        return _json_text(target)
    if isinstance(target, Path):
        path = target
    elif isinstance(target, str):
        path = Path(target)
        if not path_exists(path):
            return _json_text(target)
    else:
        return _json_text(target)

    if path.is_dir():
        items = [
            json.loads(file_path.read_text(encoding="utf-8"))
            for file_path in sorted(path.glob("*.json"))
            if not file_path.name.endswith(".sig.json")
        ]
        return _json_text(items)
    return path.read_text(encoding="utf-8")


def verify_chain(target: Any, *, mode: str = "strict") -> ChainVerificationReport:
    return ChainVerificationReport.model_validate_json(_core.verify_chain(_chain_json(target), mode))


def verify_chain_path(path: str | Path, *, mode: str = "strict") -> ChainVerificationReport:
    return verify_chain(Path(path), mode=mode)


def validate(path: str | Path, *, mode: str = "strict") -> list[tuple[Path, bool, str]]:
    target = Path(path)
    files = [target] if target.is_file() else sorted(target.glob("*.json"))
    results: list[tuple[Path, bool, str]] = []
    for file_path in files:
        if file_path.name.endswith(".sig.json"):
            continue
        report = verify_path(file_path, mode=mode)
        if any(finding.code == "UNSUPPORTED_PROFILE" for finding in report.findings):
            results.append((file_path, False, f"unsupported profile {report.profile!r}"))
            continue
        if report.schema_validity == "FAIL":
            failure = next((finding.message for finding in report.findings if finding.severity == "FAIL"), "schema invalid")
            results.append((file_path, False, failure))
            continue
        if report.status == "WARNING":
            results.append((file_path, True, "legacy" if any(finding.code.startswith("LEGACY_") for finding in report.findings) else "warning"))
            continue
        results.append((file_path, True, "ok"))
    return results


def verify_batch(path: str | Path, *, mode: str = "strict") -> list[tuple[Path, VerificationReport]]:
    target = Path(path)
    files = [target] if target.is_file() else sorted(target.glob("*.json"))
    return [(file_path, verify_path(file_path, mode=mode)) for file_path in files if not file_path.name.endswith(".sig.json")]
