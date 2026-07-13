from __future__ import annotations

import platform
from pathlib import Path
from tempfile import TemporaryDirectory

from .crypto import FileSigner, default_key_path, ensure_key_record
from .demo import demo
from .models import Finding, FindingSeverity, VerificationReport, VerificationStatus
from .render import RenderContext
from .verification import verify_path


def doctor(*, context: RenderContext | None = None) -> VerificationReport:
    active_context = context or RenderContext()
    findings: list[Finding] = []
    findings.append(
        Finding(
            severity=FindingSeverity.PASS,
            code="RUNTIME",
            message=(
                "Python runtime supported"
                if active_context.stable
                else f"Python runtime {platform.python_version()} on {platform.system()}"
            ),
        )
    )
    ensure_key_record()
    signer = FileSigner()
    findings.append(
        Finding(
            severity=FindingSeverity.PASS,
            code="KEY_READY",
            message=(
                "Development key ready"
                if active_context.stable
                else f"Development key ready at {default_key_path()}"
            ),
        )
    )
    with TemporaryDirectory() as tmpdir:
        result = demo("underwriting", out_dir=Path(tmpdir), signer=signer)
        report = verify_path(result.receipt_path)
        if report.status == VerificationStatus.PASS:
            findings.append(
                Finding(
                    severity=FindingSeverity.PASS,
                    code="DEMO_READY",
                    message="Demo receipt can be issued and verified in a clean directory.",
                )
            )
        else:
            findings.extend(report.findings)
    return VerificationReport(
        schema_validity=report.schema_validity,
        payload_integrity=report.payload_integrity,
        signature_validity=report.signature_validity,
        signer_key_id=report.signer_key_id,
        signer_identity_status=report.signer_identity_status,
        institutional_trust_status=report.institutional_trust_status,
        revocation_status=report.revocation_status,
        trust_level=report.trust_level,
        canonicalization=report.canonicalization,
        findings=findings,
    )
