from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import ValidationError

from .._receipt_requirements import missing_receipt_fields
from ..crypto.canonical import canonicalize, payload_digest
from ..crypto.keys import _b64decode
from ..geo import validate_geospatial
from ..models import (
    FieldChange,
    Finding,
    FindingSeverity,
    InkReceipt,
    InstitutionalTrustStatus,
    RevocationStatus,
    SignerIdentityStatus,
    TrustLevel,
    VerificationReport,
    VerificationStatus,
)
from ..profiles import PROFILE_NAMES, matches_profile
from ..utils import compare_values, path_exists


def _trust_identity(trust_level: TrustLevel, organization_id: str | None) -> tuple[SignerIdentityStatus, InstitutionalTrustStatus]:
    if trust_level == TrustLevel.UNSIGNED:
        return SignerIdentityStatus.NOT_ESTABLISHED, InstitutionalTrustStatus.NOT_ESTABLISHED
    if trust_level == TrustLevel.DEVELOPMENT:
        return SignerIdentityStatus.SELF_ASSERTED, InstitutionalTrustStatus.NOT_ESTABLISHED
    if trust_level == TrustLevel.REGISTERED:
        if organization_id:
            return SignerIdentityStatus.ORGANIZATION_BOUND, InstitutionalTrustStatus.REGISTRY_SUPPORTED
        return SignerIdentityStatus.NOT_ESTABLISHED, InstitutionalTrustStatus.REGISTRY_UNCHECKED
    if trust_level == TrustLevel.MANAGED:
        return SignerIdentityStatus.MANAGED, InstitutionalTrustStatus.MANAGED_TRUST
    return SignerIdentityStatus.HARDWARE_BOUND, InstitutionalTrustStatus.HARDWARE_ATTESTED


def _verify_signature(public_key: str | None, signature_value: str | None, payload: dict[str, Any]) -> bool:
    if not public_key or not signature_value:
        return False
    key = Ed25519PublicKey.from_public_bytes(_b64decode(public_key))
    key.verify(_b64decode(signature_value), canonicalize(payload))
    return True


def _is_legacy_payload(data: dict[str, Any]) -> bool:
    return "from" in data and "to" in data and "command" in data and "actor" not in data


def _legacy_report(data: dict[str, Any], signature_data: dict[str, Any] | None = None) -> VerificationReport:
    payload = dict(data)
    embedded_digest = str(payload.pop("digest", ""))
    computed = payload_digest(payload)
    findings = [
        Finding(
            severity=FindingSeverity.WARNING,
            code="LEGACY_COMPATIBILITY",
            message="Legacy Bankabil/InkReceipt artifact verified through compatibility mode.",
        )
    ]
    report = VerificationReport(
        schema_validity=VerificationStatus.PASS,
        receipt_id=str(data.get("receipt_id", "")) or None,
        payload_integrity=VerificationStatus.PASS if embedded_digest == computed else VerificationStatus.FAIL,
        signature_validity=VerificationStatus.UNAVAILABLE,
        authority_validity=VerificationStatus.UNAVAILABLE,
        evidence_completeness=VerificationStatus.UNAVAILABLE,
        trust_level=TrustLevel.DEVELOPMENT if signature_data else TrustLevel.UNSIGNED,
        signer_identity_status=SignerIdentityStatus.SELF_ASSERTED if signature_data else SignerIdentityStatus.NOT_ESTABLISHED,
        institutional_trust_status=InstitutionalTrustStatus.NOT_ESTABLISHED,
        revocation_status=RevocationStatus.NOT_CHECKED if signature_data else RevocationStatus.NOT_APPLICABLE,
        findings=findings,
        canonicalization="RFC8785-JCS-compat",
    )
    if embedded_digest != computed:
        report.findings.append(
            Finding(
                severity=FindingSeverity.FAIL,
                code="LEGACY_DIGEST_MISMATCH",
                message="Legacy receipt digest does not match the observed payload.",
                expected=embedded_digest,
                observed=computed,
            )
        )
    if signature_data:
        try:
            snapshot_ok = _verify_signature(
                signature_data.get("public_key"),
                signature_data.get("signature"),
                payload,
            )
            report.signature_validity = (
                VerificationStatus.PASS if snapshot_ok and signature_data.get("receipt_sha256") == computed else VerificationStatus.FAIL
            )
            report.signer_key_id = str(signature_data.get("key_id", "")) or None
        except Exception as exc:
            report.signature_validity = VerificationStatus.FAIL
            report.findings.append(
                Finding(
                    severity=FindingSeverity.FAIL,
                    code="LEGACY_SIGNATURE_INVALID",
                    message="Legacy signature verification failed.",
                    observed=str(exc),
                )
            )
    else:
        report.findings.append(
            Finding(
                severity=FindingSeverity.WARNING,
                code="LEGACY_UNSIGNED",
                message="Legacy artifact is unsigned and only payload structure can be checked.",
            )
        )
    return report


def _expired_signature_finding(receipt: InkReceipt) -> Finding | None:
    signature = receipt.integrity.signature
    if signature is None or signature.expires_at is None:
        return None
    if signature.expires_at >= datetime.now(UTC):
        return None
    return Finding(
        severity=FindingSeverity.WARNING,
        code="SIGNER_METADATA_EXPIRED",
        message="Signer metadata expired after the receipt was signed. Signature validity remains separate from credential freshness.",
        expected=signature.expires_at.isoformat(),
        observed=datetime.now(UTC).isoformat(),
    )


def verify_receipt(receipt: InkReceipt) -> VerificationReport:
    signature = receipt.integrity.signature
    signed_payload = receipt.integrity.signed_payload or receipt.signable_payload()
    observed_payload = receipt.signable_payload()
    expected_digest = receipt.integrity.payload_sha256
    signed_digest = payload_digest(signed_payload)
    observed_digest = payload_digest(observed_payload)
    findings: list[Finding] = []
    changes = [
        FieldChange(path=path, signed_value=signed_value, observed_value=observed_value)
        for path, signed_value, observed_value in compare_values(signed_payload, observed_payload)
    ]

    schema_validity = VerificationStatus.PASS
    payload_integrity = VerificationStatus.PASS
    signature_validity = VerificationStatus.UNAVAILABLE
    authority_validity = VerificationStatus.PASS
    evidence_completeness = VerificationStatus.PASS
    profile_validation = VerificationStatus.UNAVAILABLE
    signer_key_id = None
    trust_level = TrustLevel.UNSIGNED
    signer_identity_status = SignerIdentityStatus.NOT_ESTABLISHED
    institutional_trust_status = InstitutionalTrustStatus.NOT_ESTABLISHED
    revocation_status = RevocationStatus.NOT_APPLICABLE

    if expected_digest != signed_digest:
        payload_integrity = VerificationStatus.FAIL
        findings.append(
            Finding(
                severity=FindingSeverity.FAIL,
                code="SIGNED_PAYLOAD_DIGEST_MISMATCH",
                message="The stored signed payload does not match the recorded digest.",
                expected=expected_digest,
                observed=signed_digest,
            )
        )

    if changes:
        payload_integrity = VerificationStatus.FAIL
        for change in changes:
            findings.append(
                Finding(
                    severity=FindingSeverity.FAIL,
                    code="SIGNED_PAYLOAD_MODIFIED",
                    message="Observed payload differs from the signed payload.",
                    path=change.path,
                    expected=change.signed_value,
                    observed=change.observed_value,
                )
            )

    if signature is None:
        payload_integrity = VerificationStatus.UNAVAILABLE if not expected_digest else payload_integrity
        findings.append(
            Finding(
                severity=FindingSeverity.WARNING,
                code="UNSIGNED_RECEIPT",
                message="Receipt is unsigned. Integrity is unavailable until a signature is attached.",
            )
        )
    else:
        signer_key_id = signature.key_id
        trust_level = signature.trust_level
        signer_identity_status, institutional_trust_status = _trust_identity(trust_level, signature.organization_id)
        revocation_status = RevocationStatus.NOT_CHECKED

        try:
            snapshot_signature_ok = _verify_signature(signature.public_key, signature.value, signed_payload)
        except Exception as exc:
            snapshot_signature_ok = False
            findings.append(
                Finding(
                    severity=FindingSeverity.FAIL,
                    code="SIGNATURE_INVALID",
                    message="Signature does not validate against the signed payload snapshot.",
                    observed=str(exc),
                )
            )

        try:
            observed_signature_ok = _verify_signature(signature.public_key, signature.value, observed_payload)
        except Exception:
            observed_signature_ok = False

        if snapshot_signature_ok and observed_signature_ok and payload_integrity == VerificationStatus.PASS:
            signature_validity = VerificationStatus.PASS
        else:
            signature_validity = VerificationStatus.FAIL
            findings.append(
                Finding(
                    severity=FindingSeverity.FAIL,
                    code="OBSERVED_SIGNATURE_INVALID",
                    message="Signature is not valid for the observed payload.",
                    expected=signed_digest,
                    observed=observed_digest,
                )
            )

        expired = _expired_signature_finding(receipt)
        if expired is not None:
            revocation_status = RevocationStatus.EXPIRED
            findings.append(expired)

    missing_fields = missing_receipt_fields(receipt)
    if missing_fields:
        schema_validity = VerificationStatus.FAIL
        profile_validation = VerificationStatus.FAIL
        for field_name in missing_fields:
            findings.append(
                Finding(
                    severity=FindingSeverity.FAIL,
                    code="MISSING_REQUIRED_FIELD",
                    message=f"Receipt is missing required field {field_name!r}.",
                    path=field_name,
                )
            )

    if not receipt.evidence:
        schema_validity = VerificationStatus.FAIL
        findings.append(
            Finding(
                severity=FindingSeverity.FAIL,
                code="MISSING_EVIDENCE",
                message="Receipt must include at least one evidence reference.",
            )
        )

    if not receipt.controls:
        schema_validity = VerificationStatus.FAIL
        findings.append(
            Finding(
                severity=FindingSeverity.FAIL,
                code="MISSING_CONTROLS",
                message="Receipt must include at least one control result.",
            )
        )

    if receipt.profile not in PROFILE_NAMES:
        schema_validity = VerificationStatus.FAIL
        findings.append(
            Finding(
                severity=FindingSeverity.FAIL,
                code="UNSUPPORTED_PROFILE",
                message="Receipt profile is unsupported for this verifier.",
                path="profile",
                observed=receipt.profile,
            )
        )
        profile_validation = VerificationStatus.FAIL
    elif missing_fields:
        profile_validation = VerificationStatus.FAIL
    elif not matches_profile(receipt, receipt.profile):
        schema_validity = VerificationStatus.FAIL
        profile_validation = VerificationStatus.FAIL
        findings.append(
            Finding(
                severity=FindingSeverity.FAIL,
                code="PROFILE_MISMATCH",
                message="Receipt does not satisfy the declared profile.",
                path="profile",
                expected=receipt.profile,
                observed=receipt.action.value if receipt.action is not None else None,
            )
        )
    else:
        profile_validation = VerificationStatus.PASS

    if (
        receipt.authority is not None
        and receipt.review is not None
        and (receipt.authority.approval_required or receipt.review.required)
        and not receipt.review.complete
    ):
        authority_validity = VerificationStatus.WARNING
        findings.append(
            Finding(
                severity=FindingSeverity.WARNING,
                code="AUTHORITY_REVIEW_REQUIRED",
                message="Receipt requires human approval or review before authority can be treated as complete.",
                path="review.status",
                observed=receipt.review.status.value,
            )
        )

    incomplete_evidence_paths = [
        f"evidence[{index}].completeness"
        for index, item in enumerate(receipt.evidence or [])
        if item.completeness.lower() != "complete"
    ]
    missing_evidence = receipt.uncertainty.missing_evidence if receipt.uncertainty is not None else []
    if incomplete_evidence_paths or missing_evidence:
        evidence_completeness = VerificationStatus.WARNING
        findings.append(
            Finding(
                severity=FindingSeverity.WARNING,
                code="EVIDENCE_INCOMPLETE",
                message="Evidence completeness is limited. Integrity and signature validity remain separate from evidentiary sufficiency.",
                path=incomplete_evidence_paths[0] if incomplete_evidence_paths else "uncertainty.missing_evidence",
                observed=missing_evidence or incomplete_evidence_paths,
            )
        )

    geospatial_findings = validate_geospatial(receipt.geospatial)
    if geospatial_findings:
        schema_validity = VerificationStatus.FAIL
        findings.extend(geospatial_findings)

    if (
        schema_validity == VerificationStatus.PASS
        and payload_integrity == VerificationStatus.PASS
        and signature_validity in {VerificationStatus.PASS, VerificationStatus.UNAVAILABLE}
        and not findings
    ):
        findings.append(
            Finding(
                severity=FindingSeverity.PASS,
                code="RECEIPT_VERIFIED",
                message="Structural validity, payload integrity, and signature validity passed for the observed receipt.",
            )
        )

    return VerificationReport(
        receipt_id=receipt.receipt_id,
        profile=receipt.profile,
        schema_validity=schema_validity,
        profile_validation=profile_validation,
        payload_integrity=payload_integrity,
        signature_validity=signature_validity,
        authority_validity=authority_validity,
        evidence_completeness=evidence_completeness,
        signer_key_id=signer_key_id,
        signer_identity_status=signer_identity_status,
        institutional_trust_status=institutional_trust_status,
        revocation_status=revocation_status,
        trust_level=trust_level,
        canonicalization=receipt.integrity.canonicalization,
        findings=findings,
        changes=changes,
    )


def load_receipt(path: str | Path) -> InkReceipt | dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if _is_legacy_payload(data):
        return data
    return InkReceipt.model_validate(data)


def verify_path(path: str | Path) -> VerificationReport:
    loaded = load_receipt(path)
    if isinstance(loaded, dict):
        signature_path = Path(path).with_name(f"{Path(path).stem}.sig.json")
        signature_data = json.loads(signature_path.read_text(encoding="utf-8")) if signature_path.exists() else None
        return _legacy_report(loaded, signature_data)
    return verify_receipt(loaded)


def verify_string(receipt_json: str, signature_json: str | None = None) -> VerificationReport:
    data = json.loads(receipt_json)
    if isinstance(data, dict) and _is_legacy_payload(data):
        signature_data = json.loads(signature_json) if signature_json else None
        return _legacy_report(data, signature_data)
    return verify_receipt(InkReceipt.model_validate(data))


def verify_bytes(receipt_bytes: bytes, signature_bytes: bytes | None = None) -> VerificationReport:
    signature_json = signature_bytes.decode("utf-8") if signature_bytes else None
    return verify_string(receipt_bytes.decode("utf-8"), signature_json=signature_json)


def verify(target: Any, signature: Any = None) -> VerificationReport:
    if isinstance(target, InkReceipt):
        return verify_receipt(target)
    if isinstance(target, bytes):
        return verify_bytes(target, signature_bytes=signature if isinstance(signature, bytes) else None)
    if isinstance(target, str):
        if target == "-":
            import sys
            return verify_string(sys.stdin.read(), signature_json=signature if isinstance(signature, str) else None)
        path = Path(target)
        if path_exists(path):
            return verify_path(path)
        return verify_string(target, signature_json=signature if isinstance(signature, str) else None)
    if isinstance(target, Path):
        return verify_path(target)
    if isinstance(target, dict):
        if _is_legacy_payload(target):
            return _legacy_report(target, signature)
        return verify_receipt(InkReceipt.model_validate(target))
    raise TypeError(f"Unsupported verification target: {type(target).__name__}")


def validate(path: str | Path) -> list[tuple[Path, bool, str]]:
    target = Path(path)
    files = [target] if target.is_file() else sorted(target.glob("*.json"))
    results = []
    for file_path in files:
        if file_path.name.endswith(".sig.json"):
            continue
        try:
            loaded = load_receipt(file_path)
            if isinstance(loaded, dict):
                results.append((file_path, True, "legacy"))
            else:
                report = verify_receipt(loaded)
                if loaded.profile not in PROFILE_NAMES:
                    results.append((file_path, False, f"unsupported profile {loaded.profile!r}"))
                elif report.schema_validity == VerificationStatus.FAIL:
                    failure = next((finding.message for finding in report.findings if finding.severity == FindingSeverity.FAIL), "schema invalid")
                    results.append((file_path, False, failure))
                elif not matches_profile(loaded, loaded.profile):
                    results.append((file_path, False, f"profile mismatch for {loaded.profile!r}"))
                else:
                    results.append((file_path, True, "ok"))
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            results.append((file_path, False, str(exc)))
    return results
