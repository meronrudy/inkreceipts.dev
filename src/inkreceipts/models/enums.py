from __future__ import annotations

from enum import Enum


class Action(str, Enum):
    RECOMMENDATION = "recommendation"
    QUOTE = "quote"
    REFERRAL = "referral"
    DECLINE = "decline"
    OVERRIDE = "override"
    BIND = "bind"
    PAYMENT_RECOMMENDATION = "payment_recommendation"
    PAYMENT = "payment"
    DISPUTE = "dispute"


class ControlStatus(str, Enum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"
    SKIPPED = "SKIPPED"


class ReviewStatus(str, Enum):
    REQUIRED = "required"
    COMPLETED = "completed"
    BYPASSED = "bypassed"
    NOT_REQUIRED = "not_required"
    ESCALATED = "escalated"
    OVERRIDDEN = "overridden"


class TrustLevel(str, Enum):
    UNSIGNED = "unsigned"
    DEVELOPMENT = "development"
    REGISTERED = "registered"
    MANAGED = "managed"
    HARDWARE = "hardware"


class VerificationStatus(str, Enum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"
    UNAVAILABLE = "UNAVAILABLE"


class SignerIdentityStatus(str, Enum):
    NOT_ESTABLISHED = "NOT_ESTABLISHED"
    SELF_ASSERTED = "SELF_ASSERTED"
    ORGANIZATION_BOUND = "ORGANIZATION_BOUND"
    MANAGED = "MANAGED"
    HARDWARE_BOUND = "HARDWARE_BOUND"


class InstitutionalTrustStatus(str, Enum):
    NOT_ESTABLISHED = "NOT_ESTABLISHED"
    REGISTRY_UNCHECKED = "REGISTRY_UNCHECKED"
    REGISTRY_SUPPORTED = "REGISTRY_SUPPORTED"
    MANAGED_TRUST = "MANAGED_TRUST"
    HARDWARE_ATTESTED = "HARDWARE_ATTESTED"


class RevocationStatus(str, Enum):
    NOT_CHECKED = "NOT_CHECKED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    ACTIVE = "ACTIVE"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


class EvidenceDisclosure(str, Enum):
    INTERNAL = "internal"
    RESTRICTED = "restricted"
    PUBLIC = "public"


class FindingSeverity(str, Enum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"
