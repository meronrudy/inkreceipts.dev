from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

from .fixtures import bankabil_demo, mock_receipt
from .metadata import LEGACY_RECEIPT_KIND, LEGACY_SDK_NAME
from .models import Finding, VerificationReport
from .signing import load_or_create_key
from .utils import _sha256_hex, _stable_json_bytes
from .verification import receipt_from_dict, sidecar_path_for_receipt, verify, verify_receipt, verify_string
from .vocabulary import Severity


def doctor() -> VerificationReport:
    findings: List[Finding] = []
    checks: List[Tuple[str, bool, str]] = [
        ("PYTHON_VERSION", sys.version_info >= (3, 8), "Python 3.8+ required."),
    ]

    key_record = load_or_create_key()
    checks.extend(
        [
            ("LOCAL_KEY_READY", bool(key_record.get("key_id")), "Local Ed25519 developer key is ready."),
            ("LOCAL_PUBLIC_KEY", bool(key_record.get("public_key")), "Local public key is stored for verification."),
        ]
    )

    receipt = mock_receipt("loan_decision", seed=42)
    signature = receipt.sign()
    roundtrip = verify_receipt(receipt, signature=signature, require_signature=True)
    checks.append(("SIGN_VERIFY_ROUNDTRIP", roundtrip.status == "PASS", "Receipt sign/verify round-trip passes."))

    with tempfile.TemporaryDirectory() as tmpdir:
        target_dir = Path(tmpdir)
        receipt_path = receipt.write_json(target_dir / "doctor-receipt.json")
        signature.write_json(sidecar_path_for_receipt(receipt_path))
        path_report = verify(receipt_path)
        checks.append(("SIDECAR_DISCOVERY", path_report.status == "PASS", "Path verification discovers and validates the sidecar."))

    demo_result = bankabil_demo()
    checks.append(("DEMO_READY", demo_result.report.status == "PASS", "Five-minute demo artifacts verify successfully."))

    legacy_data = receipt.to_json()
    legacy_data["kind"] = LEGACY_RECEIPT_KIND
    legacy_data["sdk"] = LEGACY_SDK_NAME
    legacy_data["digest"] = receipt_from_dict({**legacy_data, "digest": ""}).digest()
    legacy_report = verify_string(json.dumps(legacy_data))
    checks.append(("LEGACY_UNSIGNED", legacy_report.status == "WARNING", "Legacy unsigned receipts are labeled honestly."))

    for code, ok, message in checks:
        findings.append(
            Finding(
                severity=Severity.PASS if ok else Severity.FAIL,
                code=code,
                message=message,
            )
        )

    lawful = not any(finding.severity == Severity.FAIL for finding in findings)

    return VerificationReport(
        lawful=lawful,
        digest=_sha256_hex(_stable_json_bytes([finding.to_dict() for finding in findings])),
        findings=tuple(findings),
        verification_mode="doctor",
        integrity_verified=lawful,
    )
