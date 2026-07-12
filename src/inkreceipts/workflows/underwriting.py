from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..models import Action, Actor, Authority, Consequence, Control, Evidence, InkReceipt, Outcome, ParentReceipt, Review
from ..profiles import profile_for_action


def _receipt_parent(parent: InkReceipt | ParentReceipt | dict[str, Any]) -> ParentReceipt:
    if isinstance(parent, InkReceipt):
        return ParentReceipt(receipt_id=parent.receipt_id, sha256=parent.integrity.payload_sha256)
    return ParentReceipt.model_validate(parent)


def _issue_workflow(
    *,
    action: Action,
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    review: Review | dict[str, Any],
    outcome: Outcome | dict[str, Any],
    consequence: Consequence | dict[str, Any],
    signer: Any = None,
    parents: list[InkReceipt | ParentReceipt | dict[str, Any]] | None = None,
) -> InkReceipt:
    return InkReceipt.issue(
        action=action,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        outcome=outcome,
        consequence=consequence,
        signer=signer,
        profile=profile_for_action(action),
        parents=[_receipt_parent(item) for item in (parents or [])],
    )


def recommendation(
    *,
    submission_id: str,
    recommendation: str,
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    review: Review | dict[str, Any],
    signer: Any = None,
    premium: Decimal | None = None,
    limit: Decimal | None = None,
    currency: str = "USD",
) -> InkReceipt:
    outcome = Outcome(decision=recommendation, premium=premium, limit=limit, currency=currency, reason_code=submission_id)
    consequence = Consequence(kind=f"{recommendation}_recommended", economic_value=limit, currency=currency, summary=f"Recommendation for {submission_id}")
    return _issue_workflow(
        action=Action.RECOMMENDATION,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        outcome=outcome,
        consequence=consequence,
        signer=signer,
    )


def quote(
    *,
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    review: Review | dict[str, Any],
    premium: Decimal,
    limit: Decimal,
    signer: Any = None,
    currency: str = "USD",
    parents: list[InkReceipt | ParentReceipt | dict[str, Any]] | None = None,
) -> InkReceipt:
    return _issue_workflow(
        action=Action.QUOTE,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        outcome=Outcome(decision="quote", premium=premium, limit=limit, currency=currency),
        consequence=Consequence(kind="quote_issued", economic_value=limit, currency=currency, summary="Quote issued"),
        signer=signer,
        parents=parents,
    )


def referral(
    *,
    trigger: str,
    destination: str,
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    review: Review | dict[str, Any],
    signer: Any = None,
    parents: list[InkReceipt | ParentReceipt | dict[str, Any]] | None = None,
) -> InkReceipt:
    return _issue_workflow(
        action=Action.REFERRAL,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        outcome=Outcome(decision="referral", destination=destination, reason_code=trigger),
        consequence=Consequence(kind="referred", summary=f"Referred to {destination}"),
        signer=signer,
        parents=parents,
    )


def decline(
    *,
    reason_code: str,
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    review: Review | dict[str, Any],
    signer: Any = None,
    parents: list[InkReceipt | ParentReceipt | dict[str, Any]] | None = None,
) -> InkReceipt:
    return _issue_workflow(
        action=Action.DECLINE,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        outcome=Outcome(decision="decline", reason_code=reason_code),
        consequence=Consequence(kind="declined", summary=f"Declined for reason {reason_code}"),
        signer=signer,
        parents=parents,
    )


def override(
    *,
    prior_receipt: InkReceipt | ParentReceipt | dict[str, Any],
    reviewer: str,
    reason_code: str,
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    signer: Any = None,
) -> InkReceipt:
    return _issue_workflow(
        action=Action.OVERRIDE,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=Review(required=True, status="overridden", reviewer=reviewer, reason_code=reason_code),
        outcome=Outcome(decision="override", reason_code=reason_code),
        consequence=Consequence(kind="override_recorded", summary=f"Override approved by {reviewer}"),
        signer=signer,
        parents=[prior_receipt],
    )


def bind(
    *,
    quote_receipt: InkReceipt | ParentReceipt | dict[str, Any],
    binding_authority: str,
    subjectivities: list[str],
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    review: Review | dict[str, Any],
    signer: Any = None,
) -> InkReceipt:
    return _issue_workflow(
        action=Action.BIND,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        outcome=Outcome(decision="bind", subjectivities=subjectivities, reason_code=binding_authority),
        consequence=Consequence(kind="bound", summary=f"Bound under authority {binding_authority}"),
        signer=signer,
        parents=[quote_receipt],
    )
