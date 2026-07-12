from __future__ import annotations

from pathlib import Path

from .models import ChainVerificationReport, InkReceipt, VerificationReport, VerificationStatus


def render_verification(report: VerificationReport) -> str:
    lines = [
        f"Structural validity: {report.structural_validity.value}",
        f"Payload integrity: {report.payload_integrity.value}",
        f"Signature validity: {report.signature_validity.value}",
        f"Signer key: {report.signer_key_id or 'none'}",
        f"Signer identity: {report.signer_identity_status.value}",
        f"Institutional trust: {report.institutional_trust_status.value}",
        f"Revocation status: {report.revocation_status.value}",
        f"Trust level: {report.trust_level.value}",
        f"Verification: {report.status.value}",
    ]
    for change in report.changes:
        lines.extend(
            [
                f"Changed path: {change.path}",
                f"Signed value: {change.signed_value!r}",
                f"Observed value: {change.observed_value!r}",
            ]
        )
    return "\n".join(lines)


def render_chain_verification(report: ChainVerificationReport) -> str:
    lines = [f"Chain verification: {report.status.value}", f"Receipts: {len(report.links)}"]
    for link in report.links:
        lines.append(
            f"- {link.action} {link.receipt_id} signer={link.signer_key_id or 'none'} parents={','.join(link.parent_receipt_ids) or 'none'}"
        )
    for finding in report.findings:
        lines.append(f"- {finding.code}: {finding.message}")
    return "\n".join(lines)


def render_receipt(receipt: InkReceipt, report: VerificationReport, *, path: str | Path | None = None, next_step: str | None = None) -> str:
    authority_limit = receipt.authority.limit or "n/a"
    consequence_value = receipt.consequence.economic_value or "n/a"
    lines = [
        "CAPTURE",
        "Underwriting recommendation recorded" if receipt.action.value == "recommendation" else "Underwriting receipt recorded",
        f"Submission/Reason: {receipt.outcome.reason_code or receipt.receipt_id}",
        f"Actor: {receipt.actor.organization} / {receipt.actor.service}",
        f"Model version: {receipt.actor.model}",
        f"Policy version: {receipt.authority.profile}",
        f"Authority boundary: {receipt.authority.permitted_action} up to {authority_limit} {receipt.authority.currency}",
        "Evidence references:",
    ]
    lines.extend(f"- {item.kind}: {item.reference}" for item in receipt.evidence)
    lines.append("Control results:")
    lines.extend(f"- {item.name}: {item.status.value}" for item in receipt.controls)
    lines.extend(
        [
            f"Review status: {receipt.review.status.value}",
            f"Outcome: {receipt.outcome.decision}",
            f"Premium: {receipt.outcome.premium or 'n/a'}",
            f"Limit: {receipt.outcome.limit or 'n/a'}",
            f"Consequence: {receipt.consequence.kind}",
            f"Economic value: {consequence_value} {receipt.consequence.currency}",
            "",
            "VERIFY",
            "Structural validity, integrity, and signature status are reported separately.",
            f"Structural validity: {report.structural_validity.value}",
            f"Authority present: {'PASS' if bool(receipt.authority.principal) else 'FAIL'}",
            f"Controls recorded: {'PASS' if bool(receipt.controls) else 'FAIL'}",
            f"Signer key: {report.signer_key_id or 'none'}",
            f"Trust level: {report.trust_level.value}",
        ]
    )
    if path:
        lines.extend(["", "KEEP", f"Receipt written to {path}"])
    if next_step:
        lines.extend(["Next step", next_step])
    if report.changes:
        lines.extend(["", render_verification(report)])
    return "\n".join(lines)


def explain(report: VerificationReport) -> str:
    if report.status == VerificationStatus.PASS:
        return "Structural validity, payload integrity, and signature validity passed."
    if report.status == VerificationStatus.WARNING:
        return "Receipt can be parsed, but the trust context is incomplete or compatibility mode was used."
    if report.changes:
        first = report.changes[0]
        return f"Signed payload modified at {first.path}. The observed value no longer matches the signed value."
    if report.findings:
        return report.findings[0].message
    return "Verification unavailable."
