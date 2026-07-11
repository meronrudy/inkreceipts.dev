from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from .models import DemoResult, HolonomyLoop, InkReceipt, ReceiptSignature, VerificationReport


def _format_consequence(receipt: InkReceipt) -> str:
    if receipt.consequence is None:
        return "none"

    if receipt.consequence.amount is None:
        return receipt.consequence.summary

    amount = f"{receipt.consequence.currency} {receipt.consequence.amount:,.2f}"
    return f"{receipt.consequence.summary} ({amount})"


def render_report(
    report: VerificationReport,
    receipt: Optional[InkReceipt] = None,
    signature: Optional[ReceiptSignature] = None,
    next_step: str = "",
) -> str:
    if receipt is not None:
        return render_receipt_report(receipt, report, signature=signature, next_step=next_step)

    lines = [
        f"bankabil verification: {report.status}",
        f"mode: {report.verification_mode}",
        f"lawful: {report.lawful}",
        f"integrity: {report.integrity_status}",
    ]

    if report.signer_key_id:
        lines.append(f"signer_key_id: {report.signer_key_id}")
    if report.digest:
        lines.append(f"digest: {report.digest}")

    lines.append("")
    lines.append("findings:")
    for finding in report.findings:
        lines.append(f"- [{finding.severity.value}] {finding.code}: {finding.message}")
        if finding.expected is not None:
            lines.append(f"  expected: {finding.expected}")
        if finding.received is not None:
            lines.append(f"  received: {finding.received}")
        if finding.fix is not None:
            lines.append(f"  fix: {finding.fix}")

    return "\n".join(lines)


def render_receipt_report(
    receipt: InkReceipt,
    report: VerificationReport,
    signature: Optional[ReceiptSignature] = None,
    next_step: str = "",
) -> str:
    authority = receipt.authority
    evidence = receipt.evidence
    review = receipt.review

    lines = [
        f"bankabil verification: {report.status}",
        "",
        "Action",
        f"- name: {receipt.action or receipt.command.value}",
        f"- title: {receipt.title}",
        f"- summary: {receipt.human_readable}",
        f"- command: {receipt.command.value}",
        f"- movement: {receipt.from_institution.value} -> {receipt.to_institution.value} ({receipt.direction.value})",
        "",
        "Verification",
        f"- mode: {report.verification_mode}",
        f"- lawful: {report.lawful}",
        f"- integrity: {report.integrity_status}",
        f"- digest: {report.digest}",
        f"- signer_key_id: {report.signer_key_id or (signature.key_id if signature else 'none')}",
        "",
        "Authority",
        f"- actor: {authority.actor if authority else 'none'}",
        f"- principal: {authority.principal if authority else 'none'}",
        f"- boundary: {authority.boundary if authority else 'none'}",
        "",
        "Evidence",
        f"- reference: {evidence.reference if evidence else 'none'}",
        f"- sha256: {(evidence.sha256 if evidence else receipt.evidence_hash) or 'none'}",
        f"- summary: {evidence.summary if evidence else 'none'}",
        "",
        "Controls",
    ]

    if receipt.controls:
        for control in receipt.controls:
            lines.append(f"- [{control.result}] {control.name}: {control.detail}")
    else:
        lines.append("- none")

    lines.extend(
        [
            "",
            "Review",
            f"- status: {review.status if review else 'none'}",
            f"- reviewer: {review.reviewer if review else 'none'}",
            f"- summary: {review.summary if review else 'none'}",
            "",
            "Consequence",
            f"- value: {_format_consequence(receipt)}",
            "",
            "Versions",
            f"- model_version: {receipt.model_version or receipt.model_id or 'none'}",
            f"- policy_version: {receipt.policy_version or 'none'}",
            f"- route_id: {receipt.route_id or 'none'}",
            "",
            "Explanation",
            explain(report),
        ]
    )

    if next_step:
        lines.extend(["", "Next step", next_step])

    return "\n".join(lines)


def render_loop_summary(loop: HolonomyLoop) -> str:
    report = loop.verify()
    lines = [
        "Supporting loop",
        f"- status: {report.status}",
        f"- holonomy_preserved: {report.holonomy_preserved}",
        f"- touches: banking={report.touches_banking}, insurance={report.touches_insurance}, legal={report.touches_legal}",
    ]
    for receipt in loop.receipts:
        lines.append(
            f"- {receipt.receipt_id}: {receipt.command.value} | {receipt.action or receipt.command.value} | "
            f"{receipt.from_institution.value}->{receipt.to_institution.value}"
        )
    return "\n".join(lines)


def render_demo(result: DemoResult, paths: Optional[dict[str, Path]] = None) -> str:
    lines = [render_receipt_report(result.receipt, result.report, signature=result.signature, next_step=result.next_step)]
    lines.extend(
        [
            "",
            render_loop_summary(result.loop),
            "",
            "Activation",
            f"- local milestone: {result.activation_event}",
        ]
    )
    if paths:
        lines.extend(
            [
                "",
                "Artifacts",
                f"- receipt: {paths['receipt_json']}",
                f"- signature: {paths['signature_json']}",
                f"- loop: {paths['loop_json']}",
            ]
        )
    return "\n".join(lines)


def explain(target_or_report: VerificationReport | str | bytes | Path | InkReceipt | HolonomyLoop) -> str:
    from .verification import verify

    report = target_or_report if isinstance(target_or_report, VerificationReport) else verify(target_or_report)

    if report.signature_verified and report.integrity_verified and report.status == "PASS":
        return (
            f"PASS: The receipt is lawful, its digest matches the file contents, and the Ed25519 signature "
            f"from key {report.signer_key_id} validates."
        )

    if report.legacy_unsigned and report.status == "WARNING":
        return (
            "WARNING: The legacy receipt geometry is lawful, but the artifact is unsigned, so authenticity "
            "cannot be independently proven."
        )

    for finding in report.findings:
        if finding.code == "BODY_DIGEST_MISMATCH":
            return (
                "FAIL: The receipt file was changed after it was created. The digest stored inside the file no longer "
                "matches the receipt contents."
            )
        if finding.code == "SIDECAR_DIGEST_MISMATCH":
            return (
                "FAIL: The .sig.json sidecar points to a different receipt digest. The artifact pair no longer matches, "
                "which is the expected signal after tampering."
            )
        if finding.code == "SIGNATURE_INVALID":
            return (
                "FAIL: The Ed25519 signature does not validate against the current receipt bytes, so the artifact cannot "
                "be trusted as authentic."
            )
        if finding.code == "MISSING_SIGNATURE_SIDECAR":
            return (
                "FAIL: This Bankabil receipt is missing its .sig.json sidecar, so independent authenticity and tamper "
                "verification cannot run."
            )
        if finding.code == "JSON_PARSE_ERROR":
            return "FAIL: The supplied input is not valid JSON."

    if not report.findings:
        return "No findings."

    return " ".join(f"{finding.severity.value}: {finding.message}" for finding in report.findings)
