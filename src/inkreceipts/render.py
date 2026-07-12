from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .models import ChainVerificationReport, InkReceipt, VerificationReport, VerificationStatus


@dataclass(frozen=True)
class RenderContext:
    stable: bool = False


def _render_context(context: RenderContext | None) -> RenderContext:
    return context or RenderContext()


def _render_signer_key(report: VerificationReport, *, context: RenderContext) -> str:
    if not context.stable:
        return report.signer_key_id or "none"
    if report.signer_key_id:
        return "ink:key:<development>"
    return "none"


def render_verification(report: VerificationReport, *, context: RenderContext | None = None) -> str:
    active_context = _render_context(context)
    lines = [
        f"Report version: {report.report_version}",
        f"Structural validity: {report.structural_validity.value}",
        f"Payload integrity: {report.payload_integrity.value}",
        f"Signature validity: {report.signature_validity.value}",
        f"Authority validity: {report.authority_validity.value}",
        f"Evidence completeness: {report.evidence_completeness.value}",
        f"Signer identity: {report.signer_identity_status.value}",
        f"Institutional trust: {report.institutional_trust_status.value}",
        f"Revocation status: {report.revocation_status.value}",
        f"Signer key: {_render_signer_key(report, context=active_context)}",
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


def render_receipt(
    receipt: InkReceipt,
    report: VerificationReport,
    *,
    path: str | Path | None = None,
    next_step: str | None = None,
    context: RenderContext | None = None,
) -> str:
    active_context = _render_context(context)
    authority_limit = receipt.authority.limit or "n/a"
    consequence_value = receipt.consequence.economic_value or "n/a"
    submission_or_reason = receipt.outcome.reason_code or receipt.receipt_id
    if active_context.stable and submission_or_reason == receipt.receipt_id:
        submission_or_reason = "ir_<receipt_id>"
    lines = [
        "CAPTURE",
        "Underwriting recommendation recorded" if receipt.action.value == "recommendation" else "Underwriting receipt recorded",
        f"Submission/Reason: {submission_or_reason}",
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
            "Structural validity, integrity, authority, evidence completeness, and trust are reported separately.",
            f"Structural validity: {report.structural_validity.value}",
            f"Payload integrity: {report.payload_integrity.value}",
            f"Signature validity: {report.signature_validity.value}",
            f"Authority validity: {report.authority_validity.value}",
            f"Evidence completeness: {report.evidence_completeness.value}",
            f"Signer identity: {report.signer_identity_status.value}",
            f"Institutional trust: {report.institutional_trust_status.value}",
            f"Revocation status: {report.revocation_status.value}",
            f"Signer key: {_render_signer_key(report, context=active_context)}",
            f"Trust level: {report.trust_level.value}",
        ]
    )
    if path:
        lines.extend(["", "KEEP", f"Receipt written to {path}"])
    if next_step:
        lines.extend(["Next step", next_step])
    if report.changes:
        lines.extend(["", render_verification(report, context=active_context)])
    return "\n".join(lines)


def explain(report: VerificationReport) -> str:
    if report.status == VerificationStatus.PASS:
        return "Structural validity, payload integrity, and signature validity passed."
    if report.status == VerificationStatus.WARNING:
        return "Receipt can be parsed, but the trust context is incomplete or compatibility mode was used.\nRemediation: Check the trust registry or update the receipt format."
    if report.changes:
        first = report.changes[0]
        return f"Signed payload modified at {first.path}. The observed value no longer matches the signed value.\nRemediation: Obtain a fresh, untampered receipt from the issuer."
    if report.findings:
        return f"{report.findings[0].message}\nRemediation: Review the finding and correct the receipt structure or signature."
    return "Verification unavailable.\nRemediation: Ensure the receipt is well-formed and the verifier is correctly configured."


def render_verification_json(report: VerificationReport) -> dict[str, object]:
    return report.to_output_dict()
