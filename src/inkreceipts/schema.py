from __future__ import annotations

from .constants import AI_RISK_PROFILE_SCHEMA_ID, RECEIPT_SCHEMA_ID, UNDERWRITING_PROFILE_SCHEMA_ID
from .geo import geospatial_json_schema
from .models import Action, ControlStatus, InkReceipt, ReviewStatus, TrustLevel


def receipt_schema() -> dict:
    schema = InkReceipt.model_json_schema()
    schema["$id"] = RECEIPT_SCHEMA_ID
    schema.setdefault("properties", {})["geospatial"] = geospatial_json_schema()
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
            "geospatial": geospatial_json_schema(),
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


def ai_risk_profile_schema() -> dict:
    return {
        "$id": AI_RISK_PROFILE_SCHEMA_ID,
        "title": "AI Risk Receipt Profile v0.1",
        "type": "object",
        "required": [
            "actor",
            "authority",
            "evidence",
            "controls",
            "review",
            "outcome",
            "consequence",
            "exposure",
            "uncertainty",
            "dependencies",
        ],
        "properties": {
            "action": {"enum": [item.value for item in Action]},
            "actor": {
                "type": "object",
                "required": ["organization", "service", "model"],
                "properties": {
                    "model_provider": {"type": ["string", "null"]},
                    "model_family": {"type": ["string", "null"]},
                    "model_version": {"type": ["string", "null"]},
                    "agent_framework": {"type": ["string", "null"]},
                    "policy_version": {"type": ["string", "null"]},
                    "instruction_set_reference": {"type": ["string", "null"]},
                },
            },
            "authority": {
                "type": "object",
                "properties": {
                    "approval_required": {"type": "boolean"},
                    "authority_source": {"type": ["string", "null"]},
                    "human_override_state": {"type": ["string", "null"]},
                },
            },
            "evidence": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "retrieval_source": {"type": ["string", "null"]},
                        "provenance": {"type": ["string", "null"]},
                        "completeness": {"type": "string"},
                    },
                },
            },
            "controls": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "status": {"enum": [item.value for item in ControlStatus]},
                        "configured": {"type": "boolean"},
                        "invoked": {"type": "boolean"},
                        "attestation_state": {"type": ["string", "null"]},
                    },
                },
            },
            "review": {
                "type": "object",
                "properties": {"status": {"enum": [item.value for item in ReviewStatus]}},
            },
            "exposure": {"type": "object"},
            "uncertainty": {"type": "object"},
            "dependencies": {"type": "object"},
            "geospatial": geospatial_json_schema(),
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
