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


def _geospatial_summary(receipt: InkReceipt) -> tuple[int, int] | None:
    geospatial = receipt.geospatial
    if geospatial is None:
        return None
    if isinstance(geospatial, dict):
        payload = geospatial
    elif hasattr(geospatial, "model_dump"):
        payload = geospatial.model_dump(mode="json")
    else:
        return None
    points = payload.get("points")
    calculations = payload.get("calculations")
    point_count = len(points) if isinstance(points, dict) else 0
    calculation_count = len(calculations) if isinstance(calculations, list) else 0
    return point_count, calculation_count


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
    authority = receipt.authority
    actor = receipt.actor
    review = receipt.review
    outcome = receipt.outcome
    consequence = receipt.consequence
    action = receipt.action
    evidence = receipt.evidence or []
    controls = receipt.controls or []

    authority_limit = authority.limit if authority is not None and authority.limit is not None else "n/a"
    consequence_value = consequence.economic_value if consequence is not None and consequence.economic_value is not None else "n/a"
    submission_or_reason = outcome.reason_code if outcome is not None and outcome.reason_code else receipt.receipt_id
    if active_context.stable and submission_or_reason == receipt.receipt_id:
        submission_or_reason = "ir_<receipt_id>"
    lines = [
        "CAPTURE",
        "Underwriting recommendation recorded" if action is not None and action.value == "recommendation" else "Underwriting receipt recorded",
        f"Submission/Reason: {submission_or_reason}",
        f"Actor: {(actor.organization if actor is not None else 'unknown')} / {(actor.service if actor is not None else 'unknown')}",
        f"Model version: {actor.model if actor is not None else 'unknown'}",
        f"Policy version: {authority.profile if authority is not None else 'unknown'}",
        (
            "Authority boundary: "
            f"{authority.permitted_action if authority is not None else 'unknown'} "
            f"up to {authority_limit} {authority.currency if authority is not None else 'USD'}"
        ),
        "Evidence references:",
    ]
    lines.extend(f"- {item.kind}: {item.reference}" for item in evidence)
    lines.append("Control results:")
    lines.extend(f"- {item.name}: {item.status.value}" for item in controls)
    lines.extend(
        [
            f"Review status: {review.status.value if review is not None else 'unknown'}",
            f"Outcome: {outcome.decision if outcome is not None else 'unknown'}",
            f"Premium: {outcome.premium if outcome is not None and outcome.premium is not None else 'n/a'}",
            f"Limit: {outcome.limit if outcome is not None and outcome.limit is not None else 'n/a'}",
            f"Consequence: {consequence.kind if consequence is not None else 'unknown'}",
            f"Economic value: {consequence_value} {consequence.currency if consequence is not None else 'USD'}",
        ]
    )
    geospatial_summary = _geospatial_summary(receipt)
    if geospatial_summary is not None:
        point_count, calculation_count = geospatial_summary
        lines.extend(
            [
                "Geospatial: WGS84 geodesic context attached",
                f"Geo points: {point_count}",
                f"Geo calculations: {calculation_count}",
            ]
        )
    lines.extend(
        [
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
