from __future__ import annotations

from .constants import RECEIPT_SCHEMA_ID, UNDERWRITING_PROFILE_SCHEMA_ID
from .models import Action, ControlStatus, InkReceipt, ReviewStatus, TrustLevel


def receipt_schema() -> dict:
    schema = InkReceipt.model_json_schema()
    schema["$id"] = RECEIPT_SCHEMA_ID
    return schema


def underwriting_profile_schema() -> dict:
    return {
        "$id": UNDERWRITING_PROFILE_SCHEMA_ID,
        "title": "Underwriting Profile v0.1",
        "type": "object",
        "required": [
            "action",
            "actor",
            "authority",
            "evidence",
            "controls",
            "review",
            "outcome",
            "consequence",
        ],
        "properties": {
            "action": {"enum": [item.value for item in Action]},
            "controls": {
                "type": "array",
                "minItems": 1,
                "items": {"type": "object", "properties": {"status": {"enum": [item.value for item in ControlStatus]}}},
            },
            "review": {
                "type": "object",
                "properties": {"status": {"enum": [item.value for item in ReviewStatus]}},
            },
            "integrity": {
                "type": "object",
                "properties": {
                    "signature": {
                        "type": ["object", "null"],
                        "properties": {"trust_level": {"enum": [item.value for item in TrustLevel]}},
                    }
                },
            },
        },
    }
