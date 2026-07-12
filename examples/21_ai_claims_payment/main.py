from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

import inkreceipts


def _shared_inputs() -> dict[str, object]:
    return {
        "actor": inkreceipts.Actor(
            organization="lloyds-claims-service",
            service="claims-payment-assistant",
            model="claims-assistant",
            environment="production",
            model_provider="openai",
            model_family="gpt-5",
            model_version="2026-07",
            agent_framework="inkreceipts-demo",
            policy_version="claims-payment-2026-07",
            instruction_set_reference="policy://claims/payment-assistant/v1",
        ),
        "authority": inkreceipts.Authority(
            principal="claims-tpa",
            permitted_action="payment",
            profile="lloyds-claims-payment-2026",
            limit=Decimal("25000.00"),
            approval_required=True,
            authority_source="claims://delegated-authority/2026",
            human_override_state="available",
        ),
        "evidence": [
            inkreceipts.Evidence(
                kind="claim-file",
                reference="claim://CLM-2041",
                sha256="c" * 64,
                media_type="application/json",
                classification="restricted",
                retrieval_source="claims-api",
                provenance="claim-handler-upload",
            ),
            inkreceipts.Evidence(
                kind="policy-wording",
                reference="policy://wording/2026/home",
                sha256="d" * 64,
                media_type="application/pdf",
                classification="restricted",
                retrieval_source="policy-repository",
                provenance="document-store",
            ),
        ],
        "controls": [
            inkreceipts.Control(
                name="fraud-screen",
                status=inkreceipts.ControlStatus.PASS,
                detail="No fraud indicators detected by the configured claims screen.",
                configured=True,
                invoked=True,
                attestation_state="self_attested",
            ),
            inkreceipts.Control(
                name="authority-threshold-check",
                status=inkreceipts.ControlStatus.PASS,
                detail="Recommended payment remains within delegated claims authority.",
                configured=True,
                invoked=True,
                attestation_state="self_attested",
            ),
        ],
        "review": inkreceipts.Review(
            required=True,
            status=inkreceipts.ReviewStatus.COMPLETED,
            reviewer="claims-manager-07",
            reason_code="human-claims-approval",
            summary="Human manager approved the payment recommendation before execution.",
        ),
        "exposure": inkreceipts.Exposure(
            affected_asset="domestic-property-claim",
            affected_party="insured://homeowner-2041",
            economic_value=Decimal("12000.00"),
            reversibility="reversible-before-payment",
            potential_severity_band="medium",
            jurisdiction="UK",
        ),
        "uncertainty": inkreceipts.Uncertainty(
            confidence=0.81,
            missing_evidence=[],
            model_disagreement="minor variance between fraud score and policy extraction confidence",
            out_of_distribution=False,
            unresolved_ambiguity="Subrogation path remains open after payment.",
        ),
        "dependencies": inkreceipts.DependencyContext(
            model_provider="openai",
            cloud_provider="azure",
            region="uksouth",
            identity_provider="entra-id",
            retrieval_corpus="claims-manual-2026",
            policy_engine="rules://claims/payment/v1",
            external_tools=["fraud-screen", "policy-parser"],
        ),
    }


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    data = _shared_inputs()

    recommendation = inkreceipts.payment_recommendation(
        claim_id="CLM-2041",
        recommendation="approve_payment",
        actor=data["actor"],
        authority=data["authority"],
        evidence=data["evidence"],
        controls=data["controls"],
        review=data["review"],
        consequence=inkreceipts.Consequence(
            kind="payment_recommended",
            economic_value=Decimal("12000.00"),
            summary="Assistant recommended payment pending human approval.",
            operational_consequence="payment queued for approval",
        ),
        exposure=data["exposure"],
        uncertainty=data["uncertainty"],
        dependencies=data["dependencies"],
    )
    recommendation_path = recommendation.write_json(out / "claim-payment-recommendation.json")

    payment = inkreceipts.payment(
        recommendation_receipt=recommendation,
        actor=data["actor"],
        authority=data["authority"],
        evidence=data["evidence"],
        controls=data["controls"],
        review=data["review"],
        consequence=inkreceipts.Consequence(
            kind="payment_executed",
            economic_value=Decimal("12000.00"),
            summary="Approved claim payment executed.",
            operational_consequence="payment settled",
        ),
        exposure=data["exposure"],
        uncertainty=data["uncertainty"],
        dependencies=data["dependencies"],
    )
    payment_path = payment.write_json(out / "claim-payment.json")

    dispute = inkreceipts.dispute(
        payment_receipt=payment,
        reason_code="post-payment-liability-dispute",
        actor=data["actor"],
        authority=data["authority"],
        evidence=data["evidence"],
        controls=data["controls"],
        review=data["review"],
        consequence=inkreceipts.Consequence(
            kind="dispute_opened",
            economic_value=Decimal("12000.00"),
            summary="Post-payment dispute opened for reconstruction.",
            operational_consequence="claim escalated",
        ),
        exposure=data["exposure"],
        uncertainty=data["uncertainty"],
        dependencies=data["dependencies"],
    )
    dispute_path = dispute.write_json(out / "claim-payment-dispute.json")

    valid_chain = [recommendation.to_json(), payment.to_json(), dispute.to_json()]
    valid_chain_path = out / "claim-payment-chain.json"
    valid_chain_path.write_text(json.dumps(valid_chain, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    broken_payment = payment.to_json()
    broken_payment["parents"][0]["sha256"] = "0" * 64
    invalid_chain_path = out / "claim-payment-chain-invalid.json"
    invalid_chain_path.write_text(
        json.dumps([recommendation.to_json(), broken_payment, dispute.to_json()], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    valid_report = inkreceipts.verify_chain(valid_chain_path)
    invalid_report = inkreceipts.verify_chain(invalid_chain_path)

    print(f"recommendation={recommendation_path}")
    print(f"payment={payment_path}")
    print(f"dispute={dispute_path}")
    print(f"valid_chain={valid_report.status.value}")
    print(f"invalid_chain={invalid_report.status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
