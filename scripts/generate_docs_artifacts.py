from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DOCS_GENERATED = ROOT / "docs" / "generated"
PUBLIC_GENERATED = ROOT / "public" / "generated"
DATA_GENERATED = ROOT / "data" / "generated"
SCHEMAS = ROOT / "schemas"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import inkreceipts  # noqa: E402
from inkreceipts.cli import build_parser  # noqa: E402
from inkreceipts.schema import manifest_schema, plugin_manifest_schema, policy_schema, receipt_schema  # noqa: E402


def _json_text(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _stable(value: object) -> object:
    if isinstance(value, dict):
        stable: dict[str, object] = {}
        for key, item in value.items():
            if key == "receipt_id":
                stable[key] = "ir_demo"
            elif key == "action_id":
                stable[key] = "action_demo"
            elif key in {"issued_at", "observed_at"}:
                stable[key] = {"unix_seconds": 0, "nanos": 0}
            elif key == "artifacts_written" and isinstance(item, list):
                stable[key] = [
                    part[part.index("artifacts/") :] if isinstance(part, str) and "artifacts/" in part else str(Path(part).name)
                    for part in item
                ]
            elif key == "digest" and isinstance(item, str) and HEX64.match(item):
                stable[key] = "0" * 64
            elif key == "signature" and isinstance(item, str):
                stable[key] = "SIGNATURE"
            elif key == "public_key" and isinstance(item, str):
                stable[key] = "PUBLIC_KEY"
            else:
                stable[key] = _stable(item)
        return stable
    if isinstance(value, list):
        return [_stable(item) for item in value]
    if isinstance(value, str):
        if value.startswith("ir_"):
            return "ir_demo"
        if value.startswith("action_"):
            return "action_demo"
        if "artifacts/" in value:
            return value[value.index("artifacts/") :]
    return value


def _collect_artifacts() -> dict[Path, str]:
    outputs: dict[Path, str] = {}
    with tempfile.TemporaryDirectory() as tmpdir:
        out = Path(tmpdir) / "receipts"
        demo_result = inkreceipts.demo(out=out)
        verify_pass = inkreceipts.verify(out / "ink_receipt.v2.json")
        tampered = json.loads((out / "ink_receipt.v2.json").read_text(encoding="utf-8"))
        tampered["signing"]["signature"] = "AAAA"
        verify_fail = inkreceipts.verify(tampered)
        doctor = inkreceipts.doctor()

        outputs[DOCS_GENERATED / "demo-output.txt"] = _json_text(_stable(demo_result))
        outputs[DOCS_GENERATED / "verify-pass.txt"] = _json_text(_stable(verify_pass))
        outputs[DOCS_GENERATED / "verify-fail.txt"] = _json_text(_stable(verify_fail))
        outputs[DOCS_GENERATED / "doctor-output.txt"] = _json_text(doctor)
        outputs[DOCS_GENERATED / "cli-help.txt"] = build_parser().format_help()
        outputs[DOCS_GENERATED / "python-api.json"] = _json_text({"version": inkreceipts.__version__, "exports": inkreceipts.__all__})
        outputs[DOCS_GENERATED / "version-matrix.json"] = _json_text(
            {"python_package": inkreceipts.__version__, "rust_host": inkreceipts.__version__}
        )
        outputs[DOCS_GENERATED / "finding-codes.json"] = _json_text(
            {
                "pass": ["SIGNATURE_VALID"],
                "warn": ["ISSUER_NOT_IN_REFERENCE_TRUST_SET"],
                "fail": ["PAYLOAD_HASH_MISMATCH", "SIGNATURE_INVALID"],
            }
        )

        outputs[PUBLIC_GENERATED / "ink_receipt.v2.json"] = _json_text(receipt_schema())
        outputs[PUBLIC_GENERATED / "ink_manifest.v2.json"] = _json_text(manifest_schema())
        outputs[PUBLIC_GENERATED / "ink_policy.v1.json"] = _json_text(policy_schema())
        outputs[PUBLIC_GENERATED / "ink_plugin_manifest.v1.json"] = _json_text(plugin_manifest_schema())
        outputs[PUBLIC_GENERATED / "demo-output.txt"] = outputs[DOCS_GENERATED / "demo-output.txt"]
        outputs[PUBLIC_GENERATED / "doctor-output.txt"] = outputs[DOCS_GENERATED / "doctor-output.txt"]
        outputs[PUBLIC_GENERATED / "verify-pass.txt"] = outputs[DOCS_GENERATED / "verify-pass.txt"]
        outputs[PUBLIC_GENERATED / "verify-fail.txt"] = outputs[DOCS_GENERATED / "verify-fail.txt"]
        outputs[PUBLIC_GENERATED / "cli-help.txt"] = outputs[DOCS_GENERATED / "cli-help.txt"]

        outputs[DATA_GENERATED / "python-api.json"] = outputs[DOCS_GENERATED / "python-api.json"]
        outputs[DATA_GENERATED / "version-matrix.json"] = outputs[DOCS_GENERATED / "version-matrix.json"]
        outputs[DATA_GENERATED / "runtime-artifacts.json"] = _json_text(
            {
                "demo_receipt_path": "receipts/ink_receipt.v2.json",
                "demo_manifest_path": "receipts/ink_manifest.v2.json",
                "demo_policy_path": "receipts/ink_policy.v1.json",
            }
        )
        outputs[DATA_GENERATED / "artifact-manifest.json"] = _json_text(
            {
                "artifacts": [
                    {"path": "docs/generated/demo-output.txt"},
                    {"path": "docs/generated/verify-pass.txt"},
                    {"path": "docs/generated/verify-fail.txt"},
                    {"path": "docs/generated/doctor-output.txt"},
                    {"path": "public/generated/ink_receipt.v2.json"},
                    {"path": "public/generated/ink_manifest.v2.json"},
                    {"path": "public/generated/ink_policy.v1.json"},
                    {"path": "public/generated/ink_plugin_manifest.v1.json"},
                ]
            }
        )

    return outputs


def _write(outputs: dict[Path, str], check: bool) -> int:
    drift: list[str] = []
    for path, content in outputs.items():
        if check:
            existing = path.read_text(encoding="utf-8") if path.exists() else None
            if existing != content:
                drift.append(str(path.relative_to(ROOT)))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    if check and drift:
        for item in drift:
            print(f"artifact drift: {item}", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    outputs = _collect_artifacts()
    return _write(outputs, check=args.check)


if __name__ == "__main__":
    raise SystemExit(main())
