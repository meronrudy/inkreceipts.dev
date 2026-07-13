from __future__ import annotations

from enum import StrEnum


class Action(StrEnum):
    RECOMMENDATION = "recommendation"
    QUOTE = "quote"
    REFERRAL = "referral"
    DECLINE = "decline"
    OVERRIDE = "override"
    BIND = "bind"
    PAYMENT_RECOMMENDATION = "payment_recommendation"
    PAYMENT = "payment"
    DISPUTE = "dispute"


class ControlStatus(StrEnum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"
    SKIPPED = "SKIPPED"


class ReviewStatus(StrEnum):
    REQUIRED = "required"
    COMPLETED = "completed"
    BYPASSED = "bypassed"
    NOT_REQUIRED = "not_required"
    ESCALATED = "escalated"
    OVERRIDDEN = "overridden"


class TrustLevel(StrEnum):
    UNSIGNED = "unsigned"
    DEVELOPMENT = "development"
    REGISTERED = "registered"
    MANAGED = "managed"
    HARDWARE = "hardware"


class VerificationStatus(StrEnum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"
    UNAVAILABLE = "UNAVAILABLE"


class SignerIdentityStatus(StrEnum):
    NOT_ESTABLISHED = "NOT_ESTABLISHED"
    SELF_ASSERTED = "SELF_ASSERTED"
    ORGANIZATION_BOUND = "ORGANIZATION_BOUND"
    MANAGED = "MANAGED"
    HARDWARE_BOUND = "HARDWARE_BOUND"


class InstitutionalTrustStatus(StrEnum):
    NOT_ESTABLISHED = "NOT_ESTABLISHED"
    REGISTRY_UNCHECKED = "REGISTRY_UNCHECKED"
    REGISTRY_SUPPORTED = "REGISTRY_SUPPORTED"
    MANAGED_TRUST = "MANAGED_TRUST"
    HARDWARE_ATTESTED = "HARDWARE_ATTESTED"


class RevocationStatus(StrEnum):
    NOT_CHECKED = "NOT_CHECKED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    ACTIVE = "ACTIVE"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


class EvidenceDisclosure(StrEnum):
    INTERNAL = "internal"
    RESTRICTED = "restricted"
    PUBLIC = "public"


class FindingSeverity(StrEnum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"
