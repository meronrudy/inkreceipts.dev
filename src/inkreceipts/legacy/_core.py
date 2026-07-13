from __future__ import annotations

import importlib.machinery
import importlib
import importlib.util
import site
from pathlib import Path

_NATIVE = None


def _candidate_paths() -> list[Path]:
    package_dir = Path(__file__).resolve().parent
    candidates: list[Path] = []
    for suffix in importlib.machinery.EXTENSION_SUFFIXES:
        candidates.extend(package_dir.glob(f"_inkcore*{suffix}"))
    workspace_root = package_dir.parents[1]
    for build_dir in [workspace_root / "target" / "debug", workspace_root / "target" / "release"]:
        if not build_dir.exists():
            continue
        for suffix in [*importlib.machinery.EXTENSION_SUFFIXES, ".dylib", ".so", ".pyd", ".dll"]:
            candidates.extend(build_dir.glob(f"*inkcore*{suffix}"))
    for base in [*site.getsitepackages(), site.getusersitepackages()]:
        target = Path(base) / "inkreceipts"
        if not target.exists():
            continue
        for suffix in importlib.machinery.EXTENSION_SUFFIXES:
            candidates.extend(target.glob(f"_inkcore*{suffix}"))
    unique: list[Path] = []
    for candidate in candidates:
        if candidate not in unique:
            unique.append(candidate)
    return unique


def _load_native():
    global _NATIVE
    if _NATIVE is not None:
        return _NATIVE
    try:
        _NATIVE = importlib.import_module("inkreceipts._inkcore")
        return _NATIVE
    except ImportError:
        pass
    for candidate in _candidate_paths():
        spec = importlib.util.spec_from_file_location("inkreceipts._inkcore", candidate)
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _NATIVE = module
        return module
    raise ImportError(
        "inkreceipts native core is not available. Build or install the package with the PyO3 extension first."
    )


def canonicalize(value: str) -> bytes:
    return _load_native().canonicalize(value)


def payload_digest(value: str) -> str:
    return _load_native().payload_digest(value)


def sign_receipt(receipt_json: str, key_record_json: str | None = None) -> str:
    return _load_native().sign_receipt(receipt_json, key_record_json)


def verify_receipt(receipt_json: str, mode: str | None = None, signature_json: str | None = None) -> str:
    return _load_native().verify_receipt(receipt_json, mode, signature_json)


def verify_chain(chain_json: str, mode: str | None = None) -> str:
    return _load_native().verify_chain(chain_json, mode)


def verify_disclosure_manifest(original_json: str, redacted_json: str, manifest_json: str) -> str:
    return _load_native().verify_disclosure_manifest(original_json, redacted_json, manifest_json)


def verification_exit_code(report_json: str, fail_on: str | None = None) -> int:
    return int(_load_native().verification_exit_code(report_json, fail_on))


__all__ = [
    "canonicalize",
    "payload_digest",
    "sign_receipt",
    "verification_exit_code",
    "verify_chain",
    "verify_disclosure_manifest",
    "verify_receipt",
]
