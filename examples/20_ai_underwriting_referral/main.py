from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

import inkreceipts


def _common_inputs() -> dict[str, object]:
    return {
        "actor": inkreceipts.Actor(
            organization="lloyds-coverholder",
            service="referral-assistant",
            model="referral-optimizer",
            environment="production",
            model_provider="openai",
            model_family="gpt-5",
            model_version="2026-07",
            agent_framework="inkreceipts-demo",
            policy_version="lloyds-referral-2026-07",
            instruction_set_reference="policy://ai/referral-assistant/v1",
        ),
        "authority": inkreceipts.Authority(
            principal="delegated-authority-carrier",
            permitted_action="referral",
            profile="lloyds-construction-da-2026",
            limit=Decimal("750000.00"),
            approval_required=True,
            authority_source="binder://delegated-authority/2026",
            human_override_state="available",
        ),
        "controls": [
            inkreceipts.Control(
                name="authority-threshold-check",
                status=inkreceipts.ControlStatus.PASS,
                detail="Exposure exceeds delegated bind authority and requires referral.",
                configured=True,
                invoked=True,
                attestation_state="self_attested",
            ),
            inkreceipts.Control(
                name="toxicity-screen",
                status=inkreceipts.ControlStatus.PASS,
                detail="No prohibited instruction-following behavior detected in the assistant trace.",
                configured=True,
                invoked=True,
                attestation_state="self_attested",
            ),
        ],
        "review": inkreceipts.Review(
            required=True,
            status=inkreceipts.ReviewStatus.COMPLETED,
            reviewer="senior-underwriter-14",
            reason_code="manual-referral-review",
            summary="Human referral decision recorded before quote issuance.",
        ),
        "exposure": inkreceipts.Exposure(
            affected_asset="commercial-property-portfolio",
            affected_party="insured://construction-firm",
            economic_value=Decimal("980000.00"),
            reversibility="reversible-before-bind",
            potential_severity_band="high",
            jurisdiction="UK",
        ),
        "dependencies": inkreceipts.DependencyContext(
            model_provider="openai",
            cloud_provider="azure",
            region="uksouth",
            identity_provider="entra-id",
            retrieval_corpus="construction-guidelines-2026",
            policy_engine="rules://lloyds/referral/v1",
            external_tools=["fraud-check", "cat-zone-lookup"],
        ),
    }


def _evidence(*, completeness: str = "complete") -> list[inkreceipts.Evidence]:
    return [
        inkreceipts.Evidence(
            kind="submission",
            reference="submission://LLOYDS-REF-1048",
            sha256="a" * 64,
            media_type="application/json",
            classification="restricted",
            retrieval_source="submission-api",
            provenance="broker-upload",
            completeness=completeness,
        ),
        inkreceipts.Evidence(
            kind="cat_model",
            reference="model://cat/construction/2026-07",
            sha256="b" * 64,
            media_type="application/json",
            classification="restricted",
            retrieval_source="cat-model-service",
            provenance="automated-scoring",
            completeness="complete",
        ),
    ]


def _uncertainty(*, missing_evidence: list[str] | None = None) -> inkreceipts.Uncertainty:
    return inkreceipts.Uncertainty(
        confidence=0.78,
        missing_evidence=missing_evidence or [],
        model_disagreement="moderate variance between retrieval summary and cat model rationale",
        out_of_distribution=False,
        unresolved_ambiguity="Human underwriter must confirm the final referral narrative.",
    )


def issue_receipt(*, completeness: str = "complete", missing_evidence: list[str] | None = None) -> inkreceipts.InkReceipt:
    data = _common_inputs()
    return inkreceipts.referral(
        trigger="aggregate-exposure-above-delegated-limit",
        destination="senior-underwriter",
        actor=data["actor"],
        authority=data["authority"],
        evidence=_evidence(completeness=completeness),
        controls=data["controls"],
        review=data["review"],
        exposure=data["exposure"],
        uncertainty=_uncertainty(missing_evidence=missing_evidence),
        dependencies=data["dependencies"],
    )


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    valid_receipt = issue_receipt()
    valid_path = valid_receipt.write_json(out / "ai-underwriting-referral.json")

    incomplete_receipt = issue_receipt(
        completeness="partial",
        missing_evidence=["signed loss-run attestation pending from broker"],
    )
    incomplete_path = incomplete_receipt.write_json(out / "ai-underwriting-referral-incomplete.json")

    tampered_path = out / "ai-underwriting-referral-tampered.json"
    tampered = json.loads(valid_path.read_text(encoding="utf-8"))
    tampered["outcome"]["destination"] = "junior-underwriter"
    tampered_path.write_text(json.dumps(tampered, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    valid_report = inkreceipts.verify(valid_path)
    incomplete_report = inkreceipts.verify(incomplete_path)
    tampered_report = inkreceipts.verify(tampered_path)

    print(f"valid={valid_report.status.value}")
    print(f"incomplete={incomplete_report.status.value}")
    print(f"tampered={tampered_report.status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
