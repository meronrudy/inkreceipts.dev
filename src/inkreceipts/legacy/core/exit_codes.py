from __future__ import annotations

from enum import IntEnum, StrEnum

from ..models import VerificationReport
from ..exit_codes import verification_exit_code as native_verification_exit_code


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
    fail_on = None if fail_policy == FailPolicy.DEFAULT else fail_policy.value
    return int(native_verification_exit_code(report, fail_on=fail_on))


def resolve_cli_exit_code(command_exit_code: int, *, internal_error: bool = False) -> int:
    if internal_error:
        return int(ExitCode.INTERNAL_ERROR)
    return command_exit_code
