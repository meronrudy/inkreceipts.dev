from __future__ import annotations

from enum import IntEnum, StrEnum

from ..models import VerificationReport, VerificationStatus
from .findings import (
    has_failures,
    has_payload_failure,
    has_schema_shape_failure,
    has_signature_failure,
    has_trust_unknown,
    has_unsupported_profile,
    has_warnings,
)


class ExitCode(IntEnum):
    SUCCESS = 0
    USAGE_ERROR = 2
    SCHEMA_INVALID = 3
    PAYLOAD_INVALID = 4
    SIGNATURE_INVALID = 5
    WARNING_ESCALATED = 6
    UNSUPPORTED_PROFILE = 7
    INTERNAL_ERROR = 10


class FailPolicy(StrEnum):
    DEFAULT = "default"
    WARNING = "warning"
    TRUST_UNKNOWN = "trust-unknown"


def resolve_report_exit_code(report: VerificationReport, *, fail_policy: FailPolicy = FailPolicy.DEFAULT) -> int:
    if has_unsupported_profile(report):
        return int(ExitCode.UNSUPPORTED_PROFILE)
    if report.schema_validity == VerificationStatus.FAIL or has_schema_shape_failure(report):
        return int(ExitCode.SCHEMA_INVALID)
    if report.signature_validity == VerificationStatus.FAIL or has_signature_failure(report):
        return int(ExitCode.SIGNATURE_INVALID)
    if report.payload_integrity == VerificationStatus.FAIL or has_payload_failure(report) or has_failures(report):
        return int(ExitCode.PAYLOAD_INVALID)
    if fail_policy == FailPolicy.TRUST_UNKNOWN and has_trust_unknown(report):
        return int(ExitCode.WARNING_ESCALATED)
    if fail_policy == FailPolicy.WARNING and has_warnings(report):
        return int(ExitCode.WARNING_ESCALATED)
    return int(ExitCode.SUCCESS)


def resolve_cli_exit_code(command_exit_code: int, *, internal_error: bool = False) -> int:
    if internal_error:
        return int(ExitCode.INTERNAL_ERROR)
    return command_exit_code


__all__ = ["ExitCode", "FailPolicy", "resolve_cli_exit_code", "resolve_report_exit_code"]
