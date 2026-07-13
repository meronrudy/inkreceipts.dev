from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from enum import IntEnum
from typing import Any

from .models import InstitutionalTrustStatus, RevocationStatus, VerificationReport, VerificationStatus

UNSUPPORTED_PROFILE_CODES = {"UNSUPPORTED_PROFILE", "IR-CHAIN-007"}


class ExitCode(IntEnum):
    PASS = 0
    USAGE = 2
    SCHEMA_INVALID = 3
    PAYLOAD_INTEGRITY_FAILURE = 4
    SIGNATURE_FAILURE = 5
    WARNING = 6
    UNSUPPORTED_PROFILE = 7
    INTERNAL = 10


def generated_at(*, stable: bool = False) -> str:
    if stable:
        return "stable-output"
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def command_envelope(
    *,
    command: str,
    exit_code: int,
    core_version: str,
    subject: dict[str, Any],
    payload: dict[str, Any],
    stable: bool = False,
) -> dict[str, Any]:
    envelope = {
        "command": command,
        "exit_code": int(exit_code),
        "generated_at": generated_at(stable=stable),
        "core_version": core_version,
        "subject": subject,
    }
    envelope.update(payload)
    return envelope


def trust_unknown(report: VerificationReport) -> bool:
    return (
        report.institutional_trust_status in {InstitutionalTrustStatus.NOT_ESTABLISHED, InstitutionalTrustStatus.REGISTRY_UNCHECKED}
        or report.revocation_status == RevocationStatus.NOT_CHECKED
    )


def verification_exit_code(report: VerificationReport, *, fail_on: str | None = None) -> int:
    finding_codes = {finding.code for finding in report.findings}
    if finding_codes & UNSUPPORTED_PROFILE_CODES:
        return int(ExitCode.UNSUPPORTED_PROFILE)
    if report.schema_validity == VerificationStatus.FAIL:
        return int(ExitCode.SCHEMA_INVALID)
    if report.payload_integrity == VerificationStatus.FAIL:
        return int(ExitCode.PAYLOAD_INTEGRITY_FAILURE)
    if report.signature_validity == VerificationStatus.FAIL:
        return int(ExitCode.SIGNATURE_FAILURE)
    if fail_on == "warning" and report.status == VerificationStatus.WARNING:
        return int(ExitCode.WARNING)
    if fail_on == "trust-unknown" and trust_unknown(report):
        return int(ExitCode.WARNING)
    return int(ExitCode.PASS)


def aggregate_exit_codes(codes: Iterable[int]) -> int:
    priority = {
        int(ExitCode.UNSUPPORTED_PROFILE): 0,
        int(ExitCode.SCHEMA_INVALID): 1,
        int(ExitCode.PAYLOAD_INTEGRITY_FAILURE): 2,
        int(ExitCode.SIGNATURE_FAILURE): 3,
        int(ExitCode.WARNING): 4,
        int(ExitCode.PASS): 5,
    }
    normalized = list(codes)
    if not normalized:
        return int(ExitCode.PASS)
    return min(normalized, key=lambda code: priority.get(code, 99))
