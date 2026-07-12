from __future__ import annotations

from decimal import Decimal

from tests.support import load_sdk

ink = load_sdk()


def test_underwriting_workflow_helpers_chain() -> None:
    recommendation = ink.mock_receipt("recommendation")
    referral = ink.referral(
        trigger="project_value_above_authority_limit",
        destination="senior-underwriter",
        actor=recommendation.actor,
        authority=recommendation.authority,
        evidence=recommendation.evidence,
        controls=recommendation.controls,
        review=recommendation.review,
        parents=[recommendation],
    )
    override = ink.override(
        prior_receipt=referral,
        reviewer="underwriter-218",
        reason_code="verified_mitigation",
        actor=referral.actor,
        authority=referral.authority,
        evidence=referral.evidence,
        controls=referral.controls,
    )
    quote = ink.quote(
        actor=override.actor,
        authority=override.authority,
        evidence=override.evidence,
        controls=override.controls,
        review=ink.Review(required=False, status=ink.ReviewStatus.NOT_REQUIRED),
        premium=Decimal("18420.00"),
        limit=Decimal("1000000.00"),
        parents=[override],
    )
    bound = ink.bind(
        quote_receipt=quote,
        binding_authority="BA-2026-04",
        subjectivities=["signed_application"],
        actor=quote.actor,
        authority=quote.authority,
        evidence=quote.evidence,
        controls=quote.controls,
        review=quote.review,
    )

    assert referral.parents[0].receipt_id == recommendation.receipt_id
    assert override.parents[0].receipt_id == referral.receipt_id
    assert quote.parents[0].receipt_id == override.receipt_id
    assert bound.parents[0].receipt_id == quote.receipt_id
    assert bound.verify().status == ink.VerificationStatus.PASS
    chain_report = ink.verify_chain([recommendation, referral, override, quote, bound])
    assert chain_report.status == ink.VerificationStatus.PASS
    assert chain_report.verified_order[-1] == bound.receipt_id


def test_diff_detects_decision_changes() -> None:
    original = ink.mock_receipt("quote")
    changed = ink.quote(
        actor=original.actor,
        authority=original.authority,
        evidence=original.evidence,
        controls=original.controls,
        review=original.review,
        premium=Decimal("12000.00"),
        limit=Decimal("1000000.00"),
        parents=original.parents,
    )

    paths = [path for path, _, _ in ink.diff(original, changed)]
    assert "outcome.premium" in paths


def test_chain_verification_emits_distinct_findings() -> None:
    recommendation = ink.mock_receipt("recommendation")
    referral = ink.referral(
        trigger="project_value_above_authority_limit",
        destination="senior-underwriter",
        actor=recommendation.actor,
        authority=recommendation.authority,
        evidence=recommendation.evidence,
        controls=recommendation.controls,
        review=recommendation.review,
        parents=[recommendation],
    )
    override = ink.override(
        prior_receipt=referral,
        reviewer="underwriter-218",
        reason_code="verified_mitigation",
        actor=referral.actor,
        authority=referral.authority,
        evidence=referral.evidence,
        controls=referral.controls,
    )
    quote = ink.quote(
        actor=override.actor,
        authority=override.authority,
        evidence=override.evidence,
        controls=override.controls,
        review=ink.Review(required=False, status=ink.ReviewStatus.NOT_REQUIRED),
        premium=Decimal("18420.00"),
        limit=Decimal("1000000.00"),
        parents=[override],
    )
    wrong_signer_referral = ink.referral(
        trigger="project_value_above_authority_limit",
        destination="senior-underwriter",
        actor=recommendation.actor,
        authority=recommendation.authority,
        evidence=recommendation.evidence,
        controls=recommendation.controls,
        review=recommendation.review,
        parents=[recommendation],
        signer=ink.EphemeralSigner(organization_id="other-development"),
    )
    sequence_gap_bind = ink.bind(
        quote_receipt=recommendation,
        binding_authority="BA-2026-04",
        subjectivities=["signed_application"],
        actor=recommendation.actor,
        authority=recommendation.authority,
        evidence=recommendation.evidence,
        controls=recommendation.controls,
        review=recommendation.review,
    )

    missing_parent_quote_json = quote.to_json()
    missing_parent_quote_json["parents"][0]["receipt_id"] = "missing-parent"
    missing_parent_quote = ink.InkReceipt.model_validate(missing_parent_quote_json)

    mismatched_digest_override_json = override.to_json()
    mismatched_digest_override_json["parents"][0]["sha256"] = "0" * 64
    mismatched_digest_override = ink.InkReceipt.model_validate(mismatched_digest_override_json)

    reordering_report = ink.verify_chain([quote, override])
    assert any(finding.code == "IR-CHAIN-004" for finding in reordering_report.findings)

    missing_parent_report = ink.verify_chain([missing_parent_quote])
    assert any(finding.code == "IR-CHAIN-001" for finding in missing_parent_report.findings)

    mismatched_digest_report = ink.verify_chain([recommendation, referral, mismatched_digest_override])
    assert any(finding.code == "IR-CHAIN-002" for finding in mismatched_digest_report.findings)

    sequence_gap_report = ink.verify_chain([recommendation, sequence_gap_bind])
    assert any(finding.code == "IR-CHAIN-003" for finding in sequence_gap_report.findings)

    wrong_signer_report = ink.verify_chain([recommendation, wrong_signer_referral])
    assert any(finding.code == "IR-CHAIN-005" for finding in wrong_signer_report.findings)

    invalid_authority_quote_json = quote.to_json()
    invalid_authority_quote_json["authority"]["principal"] = "different-carrier"
    invalid_authority_quote = ink.InkReceipt.model_validate(invalid_authority_quote_json)
    invalid_authority_report = ink.verify_chain([override, invalid_authority_quote])
    assert any(finding.code == "IR-CHAIN-006" for finding in invalid_authority_report.findings)

    unsupported_profile_quote_json = quote.to_json()
    unsupported_profile_quote_json["profile"] = "unsupported-profile"
    unsupported_profile_quote = ink.InkReceipt.model_validate(unsupported_profile_quote_json)
    unsupported_profile_report = ink.verify_chain([override, unsupported_profile_quote])
    assert any(finding.code == "IR-CHAIN-007" for finding in unsupported_profile_report.findings)
