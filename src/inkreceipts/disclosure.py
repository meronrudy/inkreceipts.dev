from __future__ import annotations

from typing import Any

from .models import InkReceipt, ParentReceipt
from .utils import compare_values


def _is_included(include: list[str], path: str) -> bool:
    return path in include or any(item.startswith(f"{path}.") for item in include)


def _redacted_string(value: str) -> str:
    return value if not value else "REDACTED"


def _redact_actor(data: dict[str, Any], include: list[str]) -> dict[str, Any]:
    if _is_included(include, "actor"):
        return data
    result = dict(data)
    if "actor.organization" not in include:
        result["organization"] = _redacted_string(result["organization"])
    if "actor.service" not in include:
        result["service"] = _redacted_string(result["service"])
    if "actor.model" not in include:
        result["model"] = _redacted_string(result["model"])
    if "actor.environment" not in include:
        result["environment"] = "redacted"
    return result


def _redact_authority(data: dict[str, Any], include: list[str]) -> dict[str, Any]:
    if _is_included(include, "authority"):
        return data
    result = dict(data)
    if "authority.principal" not in include:
        result["principal"] = _redacted_string(result["principal"])
    if "authority.permitted_action" not in include:
        result["permitted_action"] = _redacted_string(result["permitted_action"])
    if "authority.profile" not in include:
        result["profile"] = _redacted_string(result["profile"])
    if "authority.limit" not in include:
        result["limit"] = None
    return result


def _redact_evidence(items: list[dict[str, Any]], include: list[str]) -> list[dict[str, Any]]:
    if _is_included(include, "evidence"):
        return items
    redacted: list[dict[str, Any]] = []
    for item in items:
        row = dict(item)
        if "evidence.reference" not in include:
            row["reference"] = "redacted://evidence"
        if "evidence.classification" not in include:
            row["classification"] = None
        if "evidence.retention" not in include:
            row["retention"] = None
        redacted.append(row)
    return redacted


def _redact_controls(items: list[dict[str, Any]], include: list[str]) -> list[dict[str, Any]]:
    if _is_included(include, "controls"):
        return items
    redacted: list[dict[str, Any]] = []
    for item in items:
        row = dict(item)
        if "controls.detail" not in include:
            row["detail"] = None
        redacted.append(row)
    return redacted


def _redact_review(data: dict[str, Any], include: list[str]) -> dict[str, Any]:
    if _is_included(include, "review"):
        return data
    result = dict(data)
    if "review.reviewer" not in include:
        result["reviewer"] = None
    if "review.reason_code" not in include:
        result["reason_code"] = None
    if "review.summary" not in include:
        result["summary"] = None
    return result


def _redact_outcome(data: dict[str, Any], include: list[str]) -> dict[str, Any]:
    if _is_included(include, "outcome"):
        return data
    result = dict(data)
    for field in ["premium", "limit", "deductible", "destination", "reason_code"]:
        if f"outcome.{field}" not in include:
            result[field] = None
    if "outcome.subjectivities" not in include:
        result["subjectivities"] = []
    return result


def _redact_consequence(data: dict[str, Any], include: list[str]) -> dict[str, Any]:
    if _is_included(include, "consequence"):
        return data
    result = dict(data)
    if "consequence.economic_value" not in include:
        result["economic_value"] = None
    if "consequence.summary" not in include:
        result["summary"] = "Redacted public consequence"
    return result


def disclose(receipt: InkReceipt, include: list[str], signer: Any = None) -> InkReceipt:
    payload = receipt.signable_payload()
    disclosed = dict(payload)
    disclosed["receipt_id"] = f"{receipt.receipt_id}_public"
    disclosed["actor"] = _redact_actor(dict(payload["actor"]), include)
    disclosed["authority"] = _redact_authority(dict(payload["authority"]), include)
    disclosed["evidence"] = _redact_evidence(list(payload["evidence"]), include)
    disclosed["controls"] = _redact_controls(list(payload["controls"]), include)
    disclosed["review"] = _redact_review(dict(payload["review"]), include)
    disclosed["outcome"] = _redact_outcome(dict(payload["outcome"]), include)
    disclosed["consequence"] = _redact_consequence(dict(payload["consequence"]), include)
    disclosed["parents"] = payload.get("parents", []) + [receipt.as_parent().model_dump(mode="json")]
    disclosed_receipt = InkReceipt.model_validate(disclosed)
    return disclosed_receipt.sign(signer=signer)


def diff_disclosure(original: InkReceipt, redacted: InkReceipt) -> list[tuple[str, Any, Any]]:
    return compare_values(original.signable_payload(), redacted.signable_payload())
