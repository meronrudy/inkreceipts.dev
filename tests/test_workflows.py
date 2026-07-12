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
