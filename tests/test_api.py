from __future__ import annotations

import json
from decimal import Decimal

from tests.support import load_sdk, load_sdk_submodule

ink = load_sdk()
payload_digest = load_sdk_submodule("crypto").payload_digest


def test_mock_receipt_verify_and_profile() -> None:
    receipt = ink.mock_receipt("quote")
    report = receipt.verify()

    assert report.status == ink.VerificationStatus.PASS
    assert receipt.matches_profile("underwriting-quote-v1")
    assert receipt.outcome.premium == Decimal("18420.00")
    assert receipt.integrity.signature is not None


def test_verify_string_and_bytes() -> None:
    receipt = ink.mock_receipt("recommendation")
    report_from_string = ink.verify_string(receipt.to_json_str())
    report_from_bytes = ink.verify_bytes(receipt.to_json_str().encode("utf-8"))

    assert report_from_string.status == ink.VerificationStatus.PASS
    assert report_from_bytes.status == ink.VerificationStatus.PASS


def test_disclose_redacts_evidence_reference() -> None:
    receipt = ink.mock_receipt("quote")
    public_receipt = receipt.disclose(
        include=[
            "receipt_id",
            "action",
            "actor.organization",
            "authority",
            "controls",
            "review",
            "outcome",
            "consequence",
        ]
    )

    assert public_receipt.verify().status == ink.VerificationStatus.PASS
    assert public_receipt.evidence[0].reference == "redacted://evidence"
    assert public_receipt.parents[-1].receipt_id == receipt.receipt_id


def test_replay_returns_structured_data() -> None:
    receipt = ink.mock_receipt("quote")
    replay = ink.replay(receipt)

    assert replay.action == "quote"
    assert replay.actor.organization == "example-mga"
    assert "inkreceipts.issue(" in replay.python_snippet
    assert "inkreceipts issue --action quote" in replay.cli_snippet


def test_legacy_receipt_verifies_in_compatibility_mode() -> None:
    legacy = {
        "kind": "InkReceipt",
        "receipt_id": "legacy-1",
        "from": "model://legacy",
        "to": "carrier://example",
        "command": "quote",
        "digest": "",
    }
    legacy["digest"] = payload_digest({k: v for k, v in legacy.items() if k != "digest"})
    report = ink.verify(json.dumps(legacy))

    assert report.status == ink.VerificationStatus.WARNING
    assert report.signature_validity == ink.VerificationStatus.UNAVAILABLE
