from __future__ import annotations

from pathlib import Path

import inkreceipts


def test_demo_verify_and_schema_loaders(tmp_path: Path) -> None:
    result = inkreceipts.demo(out=tmp_path)

    assert result["receipt"]["kind"] == "ink_receipt"
    assert result["verification"]["status"] == "pass"
    assert (tmp_path / "ink_receipt.v2.json").exists()
    assert (tmp_path / "ink_manifest.v2.json").exists()

    report = inkreceipts.verify(tmp_path / "ink_receipt.v2.json")
    assert report["signature_valid"] is True
    assert report["payload_hash_matches"] is True

    from inkreceipts.schema import manifest_schema, plugin_manifest_schema, policy_schema, receipt_schema

    assert receipt_schema()["$id"].endswith("ink_receipt.v2.json")
    assert manifest_schema()["$id"].endswith("ink_manifest.v2.json")
    assert policy_schema()["$id"].endswith("ink_policy.v1.json")
    assert plugin_manifest_schema()["$id"].endswith("ink_plugin_manifest.v1.json")


def test_gate_openrouter_and_compare() -> None:
    request = {
        "adapter": "openrouter_reference",
        "action_id": "action_same",
        "receipt_profile": "thin-waist-v2",
        "input": {
            "model_slug": "openrouter/qwen-3",
            "provider_model_id": "qwen-3",
            "request": {
                "messages": [{"role": "user", "content": "hello"}],
                "temperature": 0.0,
                "authorization": "secret-token"
            },
            "response": {
                "choices": [{"message": {"content": "hi"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}
            },
            "provider_pinned": True,
            "fallbacks_allowed": False
        }
    }
    left = inkreceipts.gate({**request, "receipt_id": "ir_left"})
    right = inkreceipts.gate({**request, "receipt_id": "ir_right"})

    assert left["receipt"]["model"]["runtime"]["runtime_kind"] == "hosted_model_api"
    assert left["receipt"]["model"]["plugin"]["plugin_id_hint"] == "builtin.openrouter_reference"
    assert left["verification"]["status"] == "pass"

    comparison = inkreceipts.compare(left["receipt"], right["receipt"])
    assert comparison["comparable"] is True
    assert comparison["same_action"] is True
    assert comparison["same_policy"] is True


def test_legacy_namespace_still_exposes_underwriting_sdk() -> None:
    receipt = inkreceipts.legacy.mock_receipt("quote")
    report = receipt.verify()

    assert receipt.profile == "underwriting-quote-v1"
    assert report.status == inkreceipts.legacy.VerificationStatus.PASS
