from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..models import (
    Action,
    Actor,
    Authority,
    Consequence,
    Control,
    DependencyContext,
    Evidence,
    Exposure,
    GeospatialContext,
    InkReceipt,
    Outcome,
    ParentReceipt,
    Review,
    ReviewStatus,
    Uncertainty,
)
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
    exposure: Exposure | dict[str, Any] | None = None,
    uncertainty: Uncertainty | dict[str, Any] | None = None,
    dependencies: DependencyContext | dict[str, Any] | None = None,
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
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
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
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
    exposure: Exposure | dict[str, Any] | None = None,
    uncertainty: Uncertainty | dict[str, Any] | None = None,
    dependencies: DependencyContext | dict[str, Any] | None = None,
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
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
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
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
    exposure: Exposure | dict[str, Any] | None = None,
    uncertainty: Uncertainty | dict[str, Any] | None = None,
    dependencies: DependencyContext | dict[str, Any] | None = None,
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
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
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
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
    exposure: Exposure | dict[str, Any] | None = None,
    uncertainty: Uncertainty | dict[str, Any] | None = None,
    dependencies: DependencyContext | dict[str, Any] | None = None,
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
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
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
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
    exposure: Exposure | dict[str, Any] | None = None,
    uncertainty: Uncertainty | dict[str, Any] | None = None,
    dependencies: DependencyContext | dict[str, Any] | None = None,
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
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
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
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
    exposure: Exposure | dict[str, Any] | None = None,
    uncertainty: Uncertainty | dict[str, Any] | None = None,
    dependencies: DependencyContext | dict[str, Any] | None = None,
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
    signer: Any = None,
) -> InkReceipt:
    return _issue_workflow(
        action=Action.OVERRIDE,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=Review(required=True, status=ReviewStatus.OVERRIDDEN, reviewer=reviewer, reason_code=reason_code),
        outcome=Outcome(decision="override", reason_code=reason_code),
        consequence=Consequence(kind="override_recorded", summary=f"Override approved by {reviewer}"),
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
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
    exposure: Exposure | dict[str, Any] | None = None,
    uncertainty: Uncertainty | dict[str, Any] | None = None,
    dependencies: DependencyContext | dict[str, Any] | None = None,
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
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
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
        signer=signer,
        parents=[quote_receipt],
    )


def payment_recommendation(
    *,
    claim_id: str,
    recommendation: str,
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    review: Review | dict[str, Any],
    consequence: Consequence | dict[str, Any],
    exposure: Exposure | dict[str, Any],
    uncertainty: Uncertainty | dict[str, Any],
    dependencies: DependencyContext | dict[str, Any],
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
    signer: Any = None,
) -> InkReceipt:
    return _issue_workflow(
        action=Action.PAYMENT_RECOMMENDATION,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        outcome=Outcome(decision=recommendation, reason_code=claim_id),
        consequence=consequence,
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
        signer=signer,
    )


def payment(
    *,
    recommendation_receipt: InkReceipt | ParentReceipt | dict[str, Any],
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    review: Review | dict[str, Any],
    consequence: Consequence | dict[str, Any],
    exposure: Exposure | dict[str, Any],
    uncertainty: Uncertainty | dict[str, Any],
    dependencies: DependencyContext | dict[str, Any],
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
    signer: Any = None,
) -> InkReceipt:
    return _issue_workflow(
        action=Action.PAYMENT,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        outcome=Outcome(decision="payment"),
        consequence=consequence,
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
        signer=signer,
        parents=[recommendation_receipt],
    )


def dispute(
    *,
    payment_receipt: InkReceipt | ParentReceipt | dict[str, Any],
    reason_code: str,
    actor: Actor | dict[str, Any],
    authority: Authority | dict[str, Any],
    evidence: list[Evidence | dict[str, Any]],
    controls: list[Control | dict[str, Any]],
    review: Review | dict[str, Any],
    consequence: Consequence | dict[str, Any],
    exposure: Exposure | dict[str, Any],
    uncertainty: Uncertainty | dict[str, Any],
    dependencies: DependencyContext | dict[str, Any],
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
    signer: Any = None,
) -> InkReceipt:
    return _issue_workflow(
        action=Action.DISPUTE,
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        outcome=Outcome(decision="dispute", reason_code=reason_code, incident_state="open"),
        consequence=consequence,
        exposure=exposure,
        uncertainty=uncertainty,
        dependencies=dependencies,
        geospatial=geospatial,
        signer=signer,
        parents=[payment_receipt],
    )
