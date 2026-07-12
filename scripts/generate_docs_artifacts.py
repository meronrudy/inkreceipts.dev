from __future__ import annotations

import argparse
import base64
import copy
import difflib
import json
import os
import re
import site
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PUBLIC_GENERATED = ROOT / "public" / "generated"
DATA_GENERATED = ROOT / "data" / "generated"
SCHEMAS = ROOT / "schemas"
TEST_VECTORS = ROOT / "test_vectors" / "typescript"
HIDDEN_PYTHON_EXPORTS = {"AWSKMSSigner", "AzureKeyVaultSigner", "GoogleCloudKMSSigner", "PKCS11Signer"}
VECTOR_PRIVATE_KEY_BYTES = bytes(range(32))
CLI_BOOTSTRAP = (
    "import pathlib, sys; "
    f"sys.path.insert(0, {str(SRC)!r}); "
    "from inkreceipts.cli import run; "
    "raise SystemExit(run(sys.argv[1:]))"
)


def _import_sdk():
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    import inkreceipts  # type: ignore

    return inkreceipts


def _normalize_output(text: str, workdir: Path) -> str:
    normalized = text.replace(str(workdir), "<tmp>")
    normalized = re.sub(r"ir_\d{14}_[a-z0-9]+", "ir_<receipt_id>", normalized)
    normalized = re.sub(r"ink:key:[^\s]+", "ink:key:<development>", normalized)
    return normalized


def _pythonpath_entries() -> str:
    entries = [str(SRC)]
    for candidate in [*site.getsitepackages(), site.getusersitepackages(), os.environ.get("PYTHONPATH", "")]:
        if not candidate:
            continue
        if os.pathsep in candidate:
            entries.extend(part for part in candidate.split(os.pathsep) if part)
        else:
            entries.append(candidate)
    seen: list[str] = []
    for entry in entries:
        if entry not in seen:
            seen.append(entry)
    return os.pathsep.join(seen)


def _subprocess_env(workdir: Path, extra_env: dict[str, str] | None = None) -> dict[str, str]:
    env = {
        **os.environ,
        "PYTHONPATH": _pythonpath_entries(),
        "HOME": str(workdir),
        "USERPROFILE": str(workdir),
        "NO_COLOR": "1",
        "PYTHONNOUSERSITE": "1",
    }
    if extra_env:
        env.update(extra_env)
    return env


def _run_cli(*args: str, expect: int | None = 0, cwd: Path | None = None, extra_env: dict[str, str] | None = None) -> str:
    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = cwd or Path(tmpdir)
        env = _subprocess_env(workdir, extra_env)
        result = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, *args],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        output = _normalize_output((result.stdout + result.stderr).strip(), workdir)
        if expect is not None and result.returncode != expect:
            raise RuntimeError(f"command {' '.join(args)} returned {result.returncode}, expected {expect}\n{output}")
        return output + ("\n" if output else "")


def _canonical_json(data: Any) -> str:
    return json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _top_level_reordered_json(data: dict[str, Any]) -> str:
    ordered = {key: data[key] for key in sorted(data.keys(), reverse=True)}
    return json.dumps(ordered, indent=4, ensure_ascii=False) + "\n"


def _capture_runtime_artifacts() -> dict[str, str]:
    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = Path(tmpdir)
        env = _subprocess_env(workdir)

        demo = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "demo", "underwriting", "--out", str(workdir / "receipts")],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if demo.returncode != 0:
            raise RuntimeError(demo.stdout + demo.stderr)

        receipt = workdir / "receipts" / "underwriting-quote.json"
        verify_pass = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "verify", str(receipt)],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if verify_pass.returncode != 0:
            raise RuntimeError(verify_pass.stdout + verify_pass.stderr)

        tamper = subprocess.run(
            [
                sys.executable,
                "-c",
                CLI_BOOTSTRAP,
                "tamper",
                str(receipt),
                "--set",
                "outcome.premium=12000.00",
            ],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if tamper.returncode != 0:
            raise RuntimeError(tamper.stdout + tamper.stderr)

        tampered = workdir / "receipts" / "underwriting-quote-tampered.json"
        verify_fail = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "verify", str(tampered)],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if verify_fail.returncode == 0:
            raise RuntimeError("tampered verification unexpectedly passed")

        doctor = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "doctor"],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if doctor.returncode != 0:
            raise RuntimeError(doctor.stdout + doctor.stderr)

        return {
            "demo-output.txt": _normalize_output(demo.stdout, workdir),
            "verify-pass.txt": _normalize_output(verify_pass.stdout, workdir),
            "verify-fail.txt": _normalize_output(verify_fail.stdout, workdir),
            "doctor-output.txt": _normalize_output(doctor.stdout, workdir),
        }


def _public_python_api(ink) -> dict:
    exports = sorted(item for item in getattr(ink, "__all__", []) if item not in HIDDEN_PYTHON_EXPORTS)
    return {
        "version": ink.__version__,
        "exports": exports,
    }


def _public_enums(ink) -> dict[str, list[str]]:
    from inkreceipts.models import EvidenceDisclosure, FindingSeverity, RevocationStatus  # type: ignore

    return {
        "actions": [item.value for item in ink.Action],
        "control_statuses": [item.value for item in ink.ControlStatus],
        "review_statuses": [item.value for item in ink.ReviewStatus],
        "trust_levels": [item.value for item in ink.TrustLevel],
        "verification_statuses": [item.value for item in ink.VerificationStatus],
        "signer_identity_statuses": [item.value for item in ink.SignerIdentityStatus],
        "institutional_trust_statuses": [item.value for item in ink.InstitutionalTrustStatus],
        "revocation_statuses": [item.value for item in RevocationStatus],
        "evidence_disclosure_levels": [item.value for item in EvidenceDisclosure],
        "finding_severities": [item.value for item in FindingSeverity],
    }


def _runtime_artifact_manifest(cli_help: str, runtime_outputs: dict[str, str], sdk_version: str) -> dict[str, str]:
    return {
        "generated_at": f"inkreceipts-{sdk_version}",
        "cli_help": cli_help,
        "demo_command": "python3 -m inkreceipts demo underwriting --out receipts",
        "demo_output": runtime_outputs["demo-output.txt"],
        "verify_pass": runtime_outputs["verify-pass.txt"],
        "verify_fail": runtime_outputs["verify-fail.txt"],
        "doctor_output": runtime_outputs["doctor-output.txt"],
    }


def _finding_codes() -> dict[str, list[str]]:
    codes: dict[str, list[str]] = {}
    pattern = re.compile(r'code="([^"]+)"')
    for path in sorted((SRC / "inkreceipts").rglob("*.py")):
        found = sorted(set(pattern.findall(path.read_text(encoding="utf-8"))))
        if found:
            codes[str(path.relative_to(ROOT))] = found
    return codes


def _expected_report(report) -> dict[str, Any]:
    return {
        "structural_validity": report.structural_validity.value,
        "payload_integrity": report.payload_integrity.value,
        "signature_validity": report.signature_validity.value,
        "signer_identity": report.signer_identity_status.value,
        "institutional_trust": report.institutional_trust_status.value,
        "revocation": report.revocation_status.value,
        "trust_level": report.trust_level.value,
        "status": report.status.value,
        "change_paths": [change.path for change in report.changes],
        "finding_codes": sorted({finding.code for finding in report.findings}),
    }


def _resign_receipt_json(ink, data: dict[str, Any]):
    candidate = copy.deepcopy(data)
    candidate["integrity"] = {}
    return ink.InkReceipt.model_validate(candidate).sign()


class _VectorSigner:
    def __init__(self, ink, timestamp: datetime):
        self.ink = ink
        self.timestamp = timestamp
        self.private_key = Ed25519PrivateKey.from_private_bytes(VECTOR_PRIVATE_KEY_BYTES)
        self.public_key_bytes = self.private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.key_id = "ink:key:vector-lab:development:fixed000001"

    def sign_receipt(self, receipt):
        payload = receipt.signable_payload()
        payload_bytes = _canonical_json(payload).encode("utf-8")
        signature_value = base64.b64encode(self.private_key.sign(payload_bytes)).decode("ascii")
        signature = self.ink.Signature(
            key_id=self.key_id,
            organization_id="vector-lab",
            environment="development",
            purpose="underwriting_receipt_signing",
            issued_at=self.timestamp,
            trust_level=self.ink.TrustLevel.DEVELOPMENT,
            public_key=base64.b64encode(self.public_key_bytes).decode("ascii"),
            value=signature_value,
        )
        integrity = receipt.integrity.model_copy(
            update={
                "payload_sha256": sha256(payload_bytes).hexdigest(),
                "signature": signature,
                "signed_payload": payload,
            }
        )
        return receipt.model_copy(update={"integrity": integrity})


def _freeze_signed_receipt(ink, data: dict[str, Any], *, receipt_id: str, timestamp: datetime, signer):
    candidate = copy.deepcopy(data)
    candidate["receipt_id"] = receipt_id
    candidate["timestamp"] = timestamp.isoformat()
    candidate["integrity"] = {}
    signed = signer.sign_receipt(ink.InkReceipt.model_validate(candidate))
    signature = signed.integrity.signature
    if signature is None:
        return signed
    return signed.model_copy(
        update={
            "integrity": signed.integrity.model_copy(
                update={
                    "signature": signature.model_copy(
                        update={
                            "issued_at": timestamp,
                            "expires_at": signature.expires_at,
                        }
                    )
                }
            )
        }
    )


def _conformance_vectors(ink) -> dict[str, Any]:
    fixed_timestamp = datetime(2026, 7, 11, 0, 0, tzinfo=UTC)
    signer = _VectorSigner(ink, fixed_timestamp)
    recommendation = _freeze_signed_receipt(
        ink,
        ink.mock_receipt("recommendation").to_json(),
        receipt_id="ir_vector_recommendation",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    base_quote_json = ink.mock_receipt("quote").to_json()
    base_quote_json["parents"] = [recommendation.as_parent().model_dump(mode="json")]
    base_quote = _freeze_signed_receipt(
        ink,
        base_quote_json,
        receipt_id="ir_vector_quote",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    base_quote_json = base_quote.to_json()

    quote_case_json = base_quote.to_json_str() + "\n"
    reordered_case_json = _top_level_reordered_json(base_quote_json)

    unicode_json = copy.deepcopy(base_quote_json)
    unicode_json["actor"]["organization"] = "mga-renovación"
    unicode_json["actor"]["model"] = "contratista-riesgo-ñ"
    unicode_receipt = _freeze_signed_receipt(
        ink,
        unicode_json,
        receipt_id="ir_vector_unicode",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    unicode_case_json = unicode_receipt.to_json_str() + "\n"

    expired_json = copy.deepcopy(base_quote_json)
    expired_json["integrity"]["signature"]["expires_at"] = "2020-01-01T00:00:00+00:00"
    expired_receipt = ink.InkReceipt.model_validate(expired_json)
    expired_case_json = expired_receipt.to_json_str() + "\n"

    tampered_json = copy.deepcopy(base_quote_json)
    tampered_json["outcome"]["premium"] = "12000.00"
    tampered_case_json = json.dumps(tampered_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    cases: list[dict[str, Any]] = []
    for case_id, description, receipt_json in [
        ("quote-pass", "Deterministic quote receipt with decimal underwriting values.", quote_case_json),
        ("quote-order-whitespace-pass", "Equivalent quote receipt with reordered top-level properties and extra whitespace.", reordered_case_json),
        ("unicode-pass", "Receipt with Unicode actor fields that must canonicalize identically across languages.", unicode_case_json),
        ("expired-metadata-warning", "Receipt with expired signer metadata that should warn without failing signature validity.", expired_case_json),
        ("tampered-fail", "Observed payload mutation must fail integrity and signature verification.", tampered_case_json),
    ]:
        parsed = json.loads(receipt_json)
        report = ink.verify_string(receipt_json)
        signed_payload = parsed["integrity"].get("signed_payload") or {
            key: value for key, value in parsed.items() if key != "integrity"
        }
        cases.append(
            {
                "id": case_id,
                "description": description,
                "receipt_json": receipt_json,
                "expected": {
                    **_expected_report(report),
                    "signed_payload_canonical_json": _canonical_json(signed_payload),
                    "signed_payload_sha256": parsed["integrity"].get("payload_sha256", ""),
                },
            }
        )

    return {
        "generated_at": f"inkreceipts-{ink.__version__}",
        "canonicalization": "RFC8785-JCS",
        "signature_algorithm": "Ed25519",
        "cases": cases,
    }


def _version_matrix() -> dict:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = pyproject["project"]
    classifiers = [item for item in project.get("classifiers", []) if item.startswith("Programming Language :: Python :: 3.")]
    return {
        "package": project["name"],
        "version": project["version"],
        "requires_python": project["requires-python"],
        "supported_python": [item.rsplit("::", 1)[-1].strip() for item in classifiers],
    }


def _render() -> dict[Path, str]:
    ink = _import_sdk()
    PUBLIC_GENERATED.mkdir(parents=True, exist_ok=True)
    DATA_GENERATED.mkdir(parents=True, exist_ok=True)
    SCHEMAS.mkdir(parents=True, exist_ok=True)

    artifacts: dict[Path, str] = {}
    cli_help = _run_cli("--help")
    artifacts[PUBLIC_GENERATED / "cli-help.txt"] = cli_help
    runtime_outputs = _capture_runtime_artifacts()
    for name, content in runtime_outputs.items():
        artifacts[PUBLIC_GENERATED / name] = content
    receipt_schema = json.dumps(ink.receipt_schema(), indent=2, sort_keys=True) + "\n"
    underwriting_profile_schema = json.dumps(ink.underwriting_profile_schema(), indent=2, sort_keys=True) + "\n"
    artifacts[PUBLIC_GENERATED / "receipt-v0.1.json"] = receipt_schema
    artifacts[PUBLIC_GENERATED / "underwriting-profile-v0.1.json"] = underwriting_profile_schema
    artifacts[SCHEMAS / "receipt-v0.1.json"] = receipt_schema
    artifacts[SCHEMAS / "underwriting-profile-v0.1.json"] = underwriting_profile_schema
    artifacts[DATA_GENERATED / "python-api.json"] = json.dumps(_public_python_api(ink), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "finding-codes.json"] = json.dumps(_finding_codes(), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "version-matrix.json"] = json.dumps(_version_matrix(), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "public-enums.json"] = json.dumps(_public_enums(ink), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "runtime-artifacts.json"] = json.dumps(
        _runtime_artifact_manifest(cli_help, runtime_outputs, ink.__version__),
        indent=2,
        sort_keys=True,
    ) + "\n"
    artifacts[TEST_VECTORS / "conformance-vectors.json"] = json.dumps(
        _conformance_vectors(ink),
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
    ) + "\n"
    return artifacts


def _check(artifacts: dict[Path, str]) -> int:
    mismatches: list[str] = []
    for path, content in artifacts.items():
        if not path.exists():
            mismatches.append(f"missing generated artifact: {path}")
            continue
        current = path.read_text(encoding="utf-8")
        if current != content:
            diff = "".join(
                difflib.unified_diff(
                    current.splitlines(True),
                    content.splitlines(True),
                    fromfile=f"{path} (current)",
                    tofile=f"{path} (new)",
                    n=1,
                )
            )
            mismatches.append(f"generated artifact drift: {path}\n{diff[:2000]}")
    if mismatches:
        print("\n".join(mismatches), file=sys.stderr)
        return 1
    print("generated artifacts: PASS")
    return 0


def _write(artifacts: dict[Path, str]) -> int:
    for path, content in artifacts.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print("generated artifacts: updated")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate proof-carrying documentation artifacts.")
    parser.add_argument("--check", action="store_true", help="Check current generated artifacts for drift.")
    args = parser.parse_args()
    artifacts = _render()
    return _check(artifacts) if args.check else _write(artifacts)


if __name__ == "__main__":
    raise SystemExit(main())
