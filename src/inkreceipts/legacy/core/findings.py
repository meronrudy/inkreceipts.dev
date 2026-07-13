from __future__ import annotations

from ..models import FindingSeverity, InstitutionalTrustStatus, VerificationReport

TRUST_UNKNOWN_STATUSES = {
    InstitutionalTrustStatus.NOT_ESTABLISHED,
    InstitutionalTrustStatus.REGISTRY_UNCHECKED,
}


def has_failures(report: VerificationReport) -> bool:
    return any(finding.severity == FindingSeverity.FAIL for finding in report.findings)


def has_warnings(report: VerificationReport) -> bool:
    return any(finding.severity == FindingSeverity.WARNING for finding in report.findings)


def has_trust_unknown(report: VerificationReport) -> bool:
    return report.institutional_trust_status in TRUST_UNKNOWN_STATUSES


def has_unsupported_profile(report: VerificationReport) -> bool:
    return any(
        finding.code in {"UNSUPPORTED_PROFILE", "UNSUPPORTED_TEMPLATE_PROFILE"}
        for finding in report.findings
    )


def has_schema_shape_failure(report: VerificationReport) -> bool:
    return any(
        finding.code in {
            "SCHEMA_INVALID",
            "PROFILE_SHAPE_INVALID",
            "MISSING_REQUIRED_FIELD",
            "MISSING_EVIDENCE",
            "MISSING_CONTROLS",
            "GEO_CALCULATION_INVALID",
            "GEO_INVALID_COORDINATE",
            "GEO_INVALID_DATUM",
            "GEO_UNKNOWN_POINT_REFERENCE",
            "GEO_UNSUPPORTED_CALCULATION_KIND",
        }
        for finding in report.findings
    )


def has_signature_failure(report: VerificationReport) -> bool:
    return any(
        finding.code in {"SIGNATURE_INVALID", "OBSERVED_SIGNATURE_INVALID", "LEGACY_SIGNATURE_INVALID"}
        for finding in report.findings
    )


def has_payload_failure(report: VerificationReport) -> bool:
    return any(
        finding.code in {
            "SIGNED_PAYLOAD_DIGEST_MISMATCH",
            "SIGNED_PAYLOAD_MODIFIED",
            "LEGACY_DIGEST_MISMATCH",
        }
        for finding in report.findings
    )


__all__ = [
    "TRUST_UNKNOWN_STATUSES",
    "has_failures",
    "has_payload_failure",
    "has_schema_shape_failure",
    "has_signature_failure",
    "has_trust_unknown",
    "has_unsupported_profile",
    "has_warnings",
]
