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
        raise ValueError(f"unknown profile {profile_name!r}")
    if profile_name == DEFAULT_PROFILE:
        return receipt.action == Action.RECOMMENDATION and receipt.outcome.decision in {"quote", "referral", "decline"}
    if profile_name == "underwriting-quote-v1":
        return receipt.action == Action.QUOTE and receipt.outcome.premium is not None and receipt.outcome.limit is not None
    if profile_name == "underwriting-referral-v1":
        return receipt.action == Action.REFERRAL and bool(receipt.outcome.destination)
    if profile_name == "underwriting-override-v1":
        return receipt.action == Action.OVERRIDE and bool(receipt.review.reviewer)
    if profile_name == "underwriting-bind-v1":
        return receipt.action == Action.BIND and bool(receipt.outcome.subjectivities)
    if profile_name == "ai-risk-receipt-v0.1":
        return receipt.exposure is not None and receipt.uncertainty is not None and receipt.dependencies is not None
    return False
