from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .enums import (
    FindingSeverity,
    InstitutionalTrustStatus,
    RevocationStatus,
    SignerIdentityStatus,
    TrustLevel,
    VerificationStatus,
)


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    severity: FindingSeverity
    code: str
    message: str
    path: str | None = None
    expected: Any | None = None
    observed: Any | None = None
    fix: str | None = None


class FieldChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    signed_value: Any | None = None
    observed_value: Any | None = None


class VerificationReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    report_version: str = "0.1"
    receipt_id: str | None = None
    profile: str | None = None
    template_id: str | None = None
    schema_validity: VerificationStatus = VerificationStatus.UNAVAILABLE
    profile_validation: VerificationStatus = VerificationStatus.UNAVAILABLE
    payload_integrity: VerificationStatus = VerificationStatus.UNAVAILABLE
    signature_validity: VerificationStatus = VerificationStatus.UNAVAILABLE
    authority_validity: VerificationStatus = VerificationStatus.UNAVAILABLE
    evidence_completeness: VerificationStatus = VerificationStatus.UNAVAILABLE
    signer_key_id: str | None = None
    signer_identity_status: SignerIdentityStatus = SignerIdentityStatus.NOT_ESTABLISHED
    institutional_trust_status: InstitutionalTrustStatus = InstitutionalTrustStatus.NOT_ESTABLISHED
    revocation_status: RevocationStatus = RevocationStatus.NOT_CHECKED
    trust_level: TrustLevel = TrustLevel.UNSIGNED
    canonicalization: str | None = None
    findings: list[Finding] = Field(default_factory=list)
    changes: list[FieldChange] = Field(default_factory=list)

    @property
    def structural_validity(self) -> VerificationStatus:
        return self.schema_validity

    @property
    def status(self) -> VerificationStatus:
        severities = {finding.severity for finding in self.findings}
        if FindingSeverity.FAIL in severities:
            return VerificationStatus.FAIL
        if FindingSeverity.WARNING in severities:
            return VerificationStatus.WARNING
        if self.signature_validity == VerificationStatus.UNAVAILABLE and self.payload_integrity == VerificationStatus.UNAVAILABLE:
            return VerificationStatus.UNAVAILABLE
        return VerificationStatus.PASS

    @property
    def verified(self) -> bool:
        return self.status == VerificationStatus.PASS

    def to_output_dict(self) -> dict[str, Any]:
        return {
            "report_version": self.report_version,
            "status": self.status.value,
            "receipt_id": self.receipt_id,
            "profile": self.profile,
            "template_id": self.template_id,
            "checks": {
                "schema": self.schema_validity.value,
                "profile_validation": self.profile_validation.value,
                "payload_integrity": self.payload_integrity.value,
                "signature": self.signature_validity.value,
                "signer_identity": self.signer_identity_status.value,
                "institutional_trust": self.institutional_trust_status.value,
                "revocation": self.revocation_status.value,
                "authority_validity": self.authority_validity.value,
                "evidence_completeness": self.evidence_completeness.value,
            },
            "findings": [finding.model_dump(mode="json") for finding in self.findings],
            "changes": [change.model_dump(mode="json") for change in self.changes],
            "signer_key_id": self.signer_key_id,
            "trust_level": self.trust_level.value,
            "canonicalization": self.canonicalization,
        }


class ChainLink(BaseModel):
    model_config = ConfigDict(extra="forbid")

    receipt_id: str
    action: str
    profile: str
    parent_receipt_ids: list[str] = Field(default_factory=list)
    signer_key_id: str | None = None
    signer_organization_id: str | None = None


class ChainVerificationReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    links: list[ChainLink] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    receipt_reports: list[VerificationReport] = Field(default_factory=list)
    verified_order: list[str] = Field(default_factory=list)

    @property
    def status(self) -> VerificationStatus:
        severities = {finding.severity for finding in self.findings}
        if FindingSeverity.FAIL in severities:
            return VerificationStatus.FAIL
        if FindingSeverity.WARNING in severities:
            return VerificationStatus.WARNING
        if any(report.status == VerificationStatus.FAIL for report in self.receipt_reports):
            return VerificationStatus.FAIL
        if any(report.status == VerificationStatus.WARNING for report in self.receipt_reports):
            return VerificationStatus.WARNING
        return VerificationStatus.PASS
