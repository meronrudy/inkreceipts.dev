from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Optional, Sequence

from inkreceipts.doctor import doctor
from inkreceipts.fixtures import bankabil_demo, mock, mock_receipt
from inkreceipts.issuance import issue
from inkreceipts.metadata import __version__
from inkreceipts.models import AuthorityBoundary, Consequence, EvidenceReference, HumanReview, VerificationReport
from inkreceipts.render import render_demo, render_loop_summary, render_receipt_report, render_report
from inkreceipts.replay import replay
from inkreceipts.utils import _json_dumps
from inkreceipts.verification import load_receipt_artifact, sidecar_path_for_receipt, verify, verify_receipt
from inkreceipts.vocabulary import ArtifactProfile, Severity


def _exit_code(report: VerificationReport) -> int:
    return 0 if report.passed else 1


def _load_optional_authority(args: argparse.Namespace) -> AuthorityBoundary | None:
    if not any([args.authority_actor, args.authority_principal, args.authority_boundary]):
        return None
    return AuthorityBoundary(
        actor=args.authority_actor or "",
        principal=args.authority_principal or "",
        boundary=args.authority_boundary or "",
    )


def _load_optional_evidence(args: argparse.Namespace) -> EvidenceReference | None:
    if not any([args.evidence_kind, args.evidence_ref, args.evidence_summary, args.evidence_hash]):
        return None
    return EvidenceReference(
        kind=args.evidence_kind or "reference",
        reference=args.evidence_ref or "manual://evidence",
        sha256=args.evidence_hash or "",
        summary=args.evidence_summary or "",
    )


def _load_optional_review(args: argparse.Namespace) -> HumanReview | None:
    if not any([args.review_status, args.reviewer, args.review_summary]):
        return None
    return HumanReview(
        status=args.review_status or "",
        reviewer=args.reviewer or "",
        summary=args.review_summary or "",
    )


def _load_optional_consequence(args: argparse.Namespace) -> Consequence | None:
    if not any([args.consequence_summary, args.consequence_amount is not None]):
        return None
    return Consequence(
        summary=args.consequence_summary or "",
        amount=args.consequence_amount,
        currency=args.consequence_currency,
    )


def _cmd_demo(args: argparse.Namespace) -> int:
    result = bankabil_demo(seed=args.seed)
    paths = result.write_all(args.out)
    print(render_demo(result, paths=paths))
    return _exit_code(result.report)


def _cmd_doctor(args: argparse.Namespace) -> int:
    report = doctor()
    print(render_report(report))
    return _exit_code(report)


def _cmd_issue(args: argparse.Namespace) -> int:
    receipt = issue(
        domain=args.domain,
        command=args.command,
        event=args.event,
        invariant=args.invariant,
        receipt_id=args.receipt_id,
        title=args.title,
        action=args.action,
        authority=_load_optional_authority(args),
        evidence=_load_optional_evidence(args),
        review=_load_optional_review(args),
        consequence=_load_optional_consequence(args),
        profile=args.profile,
        evidence_hash=args.evidence_hash,
        model_id=args.model_id,
        route_id=args.route_id,
        model_version=args.model_version,
        policy_version=args.policy_version,
    )

    signature = receipt.sign()
    report = verify_receipt(receipt, signature=signature, require_signature=True)
    next_step = ""
    paths = None

    if args.out:
        paths = receipt.write_all(args.out, key_path=None, signature=signature)
        next_step = f"bankabil replay {paths['json'].name}"

    print(render_receipt_report(receipt, report, signature=signature, next_step=next_step))

    if args.format == "json":
        print(receipt.to_json_str())
    elif args.format == "md":
        print(receipt.to_markdown())
    elif args.format == "rs":
        print(receipt.to_rust())

    if paths:
        print("")
        print("wrote:")
        for kind, path in paths.items():
            print(f"- {kind}: {path}")

    return _exit_code(report)


def _cmd_verify(args: argparse.Namespace) -> int:
    path = Path(args.path)
    report = verify(path, signature=args.signature)
    if not path.exists():
        print(render_report(report))
        return _exit_code(report)

    try:
        receipt, signature = load_receipt_artifact(path, signature_path=args.signature)
        next_step = f"bankabil replay {path.name}"
        print(render_receipt_report(receipt, report, signature=signature, next_step=next_step))
    except Exception:
        print(render_report(report))

    return _exit_code(report)


def _cmd_mock(args: argparse.Namespace) -> int:
    if args.loop:
        loop = getattr(mock, args.name)(seed=args.seed)
        report = loop.verify()
        print(render_loop_summary(loop))
        print("")
        print(render_report(report))
        return _exit_code(report)

    receipt = mock_receipt(args.name, seed=args.seed)
    signature = receipt.sign()
    report = verify_receipt(receipt, signature=signature, require_signature=True)
    print(render_receipt_report(receipt, report, signature=signature))
    if args.out:
        paths = receipt.write_all(args.out, signature=signature)
        print("")
        print("wrote:")
        for kind, path in paths.items():
            print(f"- {kind}: {path}")
    return _exit_code(report)


def _cmd_tamper(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if not path.exists():
        print(render_report(verify(path)))
        return 1

    data = json.loads(path.read_text(encoding="utf-8"))
    output_path = Path(args.out) if args.out else path.with_name(f"{path.stem}-tampered{path.suffix}")

    consequence = data.get("consequence")
    if isinstance(consequence, dict) and consequence.get("amount") not in (None, ""):
        try:
            consequence["amount"] = float(consequence["amount"]) + 1.0
        except Exception:
            data["human_readable"] = f"{data.get('human_readable', '')} [tampered]"
    else:
        data["human_readable"] = f"{data.get('human_readable', '')} [tampered]"

    output_path.write_text(_json_dumps(data) + "\n", encoding="utf-8")
    original_sidecar = sidecar_path_for_receipt(path)
    tampered_sidecar = sidecar_path_for_receipt(output_path)
    if original_sidecar.exists():
        shutil.copyfile(original_sidecar, tampered_sidecar)
    print(f"wrote tampered receipt: {output_path}")
    print(f"next: bankabil verify {output_path}")
    return 0


def _cmd_replay(args: argparse.Namespace) -> int:
    print(replay(args.path))
    return 0


def build_parser(prog: str = "bankabil") -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Bankabil: signed, portable receipts for consequential AI actions.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="cmd", required=True)

    p_demo = sub.add_parser("demo", help="Generate, sign, and verify the five-minute Bankabil demo.")
    p_demo.add_argument("--seed", type=int, default=42)
    p_demo.add_argument("--out", default=".", help="Directory to write demo artifacts.")
    p_demo.set_defaults(func=_cmd_demo)

    p_doctor = sub.add_parser("doctor", help="Run local SDK diagnostics.")
    p_doctor.set_defaults(func=_cmd_doctor)

    p_issue = sub.add_parser("issue", help="Issue one signed Bankabil receipt.")
    p_issue.add_argument("domain", choices=["banking", "insurance", "legal"])
    p_issue.add_argument("command")
    p_issue.add_argument("--event", required=True, help="Human-readable AI event.")
    p_issue.add_argument("--invariant", help="Institutional invariant.")
    p_issue.add_argument("--receipt-id", help="Receipt identifier.")
    p_issue.add_argument("--title", help="Receipt title.")
    p_issue.add_argument("--action", help="Named consequential action.")
    p_issue.add_argument("--profile", default=ArtifactProfile.BANKABIL_RECEIPT.value)
    p_issue.add_argument("--evidence-hash", default="")
    p_issue.add_argument("--model-id", default="")
    p_issue.add_argument("--route-id", default="")
    p_issue.add_argument("--model-version", default="")
    p_issue.add_argument("--policy-version", default="")
    p_issue.add_argument("--authority-actor", default="")
    p_issue.add_argument("--authority-principal", default="")
    p_issue.add_argument("--authority-boundary", default="")
    p_issue.add_argument("--evidence-kind", default="")
    p_issue.add_argument("--evidence-ref", default="")
    p_issue.add_argument("--evidence-summary", default="")
    p_issue.add_argument("--review-status", default="")
    p_issue.add_argument("--reviewer", default="")
    p_issue.add_argument("--review-summary", default="")
    p_issue.add_argument("--consequence-summary", default="")
    p_issue.add_argument("--consequence-amount", type=float)
    p_issue.add_argument("--consequence-currency", default="USD")
    p_issue.add_argument("--format", choices=["none", "json", "md", "rs"], default="none")
    p_issue.add_argument("--out", help="Directory to write signed receipt artifacts.")
    p_issue.set_defaults(func=_cmd_issue)

    p_verify = sub.add_parser("verify", help="Verify a JSON receipt and its .sig.json sidecar.")
    p_verify.add_argument("path")
    p_verify.add_argument("--signature", help="Explicit path to the .sig.json sidecar.")
    p_verify.set_defaults(func=_cmd_verify)

    p_mock = sub.add_parser("mock", help="Generate deterministic mock receipts or workflows.")
    p_mock.add_argument(
        "name",
        choices=[
            "loan_decision",
            "ai_copilot_answer",
            "insurance_claim",
            "legal_notice",
            "vendor_model_route",
        ],
    )
    p_mock.add_argument("--seed", type=int, default=42)
    p_mock.add_argument("--loop", action="store_true", help="Render the supporting workflow instead of a single receipt.")
    p_mock.add_argument("--out", help="Directory to write signed receipt artifacts.")
    p_mock.set_defaults(func=_cmd_mock)

    p_tamper = sub.add_parser("tamper", help="Mutate a receipt without updating its signature sidecar.")
    p_tamper.add_argument("path")
    p_tamper.add_argument("--out", help="Output path for the tampered receipt.")
    p_tamper.set_defaults(func=_cmd_tamper)

    p_replay = sub.add_parser("replay", help="Print a copy-paste instrumentation snippet derived from a receipt.")
    p_replay.add_argument("path")
    p_replay.set_defaults(func=_cmd_replay)

    return parser


def main(argv: Optional[Sequence[str]] = None, prog: str = "bankabil") -> int:
    parser = build_parser(prog=prog)
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"{prog} error: {exc}", file=sys.stderr)
        return 1
