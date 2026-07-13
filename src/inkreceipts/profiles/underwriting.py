from __future__ import annotations

from ..constants import DEFAULT_PROFILE
from ..models import Action, InkReceipt

PROFILE_NAMES = {
    DEFAULT_PROFILE,
    "underwriting-quote-v1",
    "underwriting-referral-v1",
    "underwriting-override-v1",
    "underwriting-bind-v1",
    "ai-risk-receipt-v0.1",
}


def profile_for_action(action: Action) -> str:
    return {
        Action.RECOMMENDATION: DEFAULT_PROFILE,
        Action.QUOTE: "underwriting-quote-v1",
        Action.REFERRAL: "underwriting-referral-v1",
        Action.OVERRIDE: "underwriting-override-v1",
        Action.BIND: "underwriting-bind-v1",
        Action.DECLINE: "underwriting-referral-v1",
        Action.PAYMENT_RECOMMENDATION: "ai-risk-receipt-v0.1",
        Action.PAYMENT: "ai-risk-receipt-v0.1",
        Action.DISPUTE: "ai-risk-receipt-v0.1",
    }[action]


def matches_profile(receipt: InkReceipt, profile_name: str) -> bool:
    if profile_name not in PROFILE_NAMES:
        return False
    action = receipt.action
    outcome = receipt.outcome
    review = receipt.review
    if profile_name == DEFAULT_PROFILE:
        return action == Action.RECOMMENDATION and outcome is not None and outcome.decision in {"quote", "referral", "decline"}
    if profile_name == "underwriting-quote-v1":
        return action == Action.QUOTE and outcome is not None and outcome.premium is not None and outcome.limit is not None
    if profile_name == "underwriting-referral-v1":
        return action == Action.REFERRAL and outcome is not None and bool(outcome.destination)
    if profile_name == "underwriting-override-v1":
        return action == Action.OVERRIDE and review is not None and bool(review.reviewer)
    if profile_name == "underwriting-bind-v1":
        return action == Action.BIND and outcome is not None and bool(outcome.subjectivities)
    if profile_name == "ai-risk-receipt-v0.1":
        return receipt.exposure is not None and receipt.uncertainty is not None and receipt.dependencies is not None
    return False
