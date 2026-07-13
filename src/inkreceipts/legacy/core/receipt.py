from __future__ import annotations

UNDERWRITING_PROFILES = {
    "underwriting-recommendation-v1",
    "underwriting-quote-v1",
    "underwriting-referral-v1",
    "underwriting-override-v1",
    "underwriting-bind-v1",
}

AI_RISK_PROFILES = {
    "ai-risk-receipt-v0.1",
}


def is_underwriting_profile(profile: str) -> bool:
    return profile in UNDERWRITING_PROFILES


def is_ai_risk_profile(profile: str) -> bool:
    return profile in AI_RISK_PROFILES


def is_builtin_profile(profile: str) -> bool:
    return is_underwriting_profile(profile) or is_ai_risk_profile(profile)


__all__ = [
    "AI_RISK_PROFILES",
    "UNDERWRITING_PROFILES",
    "is_ai_risk_profile",
    "is_builtin_profile",
    "is_underwriting_profile",
]
