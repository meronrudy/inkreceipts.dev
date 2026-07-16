"""
End-to-end tests for signing and verification workflows.
"""
import json
from inkreceipts import EphemeralSigner, InkReceipt, Signature
from inkreceipts.crypto.canonical import canonicalize, payload_digest


def test_sign_and_verify_ephermal():
    # Create a simple receipt
    receipt_data = {
        "meta": {
            "schemaId": "https://schemas.inkreceipts.dev/0.1/receipt.json",
            "schemaVersion": "0.1.0"
        },
        "payload": {
            "action": "test",
            "actor": "tester",
            "authority": "test",
            "evidence": [],
            "controls": [],
            "review": {"status": "pending"},
            "outcome": {"status": "success"},
            "consequence": {"type": "info", "description": "test"}
        }
    }
    receipt = InkReceipt.model_validate(receipt_data)

    # Sign with ephemeral key (development key)
    signer = EphemeralSigner()
    signed_receipt = signer.sign_receipt(receipt)

    # Verify the signature
    # We can use the verify function from the SDK or do it manually.
    # Let's use the SDK's verify function if available, otherwise we'll do a manual check.
    from inkreceipts import verify_receipt
    verification_result = verify_receipt(signed_receipt.model_dump_json())
    assert verification_result["signature_validity"] == "PASS"

    # Tamper with the receipt
    tampered = signed_receipt.model_copy(deep=True)
    tampered.payload.outcome.status = "tampered"

    # Verify the tampered receipt should fail
    verification_result_tampered = verify_receipt(tampered.model_dump_json())
    assert verification_result_tampered["signature_validity"] == "FAIL"
    assert verification_result_tampered["payload_integrity"] == "FAIL"


def test_sign_and_verify_with_file_signer(tmp_path):
    # Test with FileSigner (development key)
    from inkreceipts import FileSigner
    key_file = tmp_path / "dev_key.json"
    signer = FileSigner(path=key_file, allow_insecure=True)
    receipt_data = {
        "meta": {
            "schemaId": "https://schemas.inkreceipts.dev/0.1/receipt.json",
            "schemaVersion": "0.1.0"
        },
        "payload": {
            "action": "test",
            "actor": "tester",
            "authority": "test",
            "evidence": [],
            "controls": [],
            "review": {"status": "pending"},
            "outcome": {"status": "success"},
            "consequence": {"type": "info", "description": "test"}
        }
    }
    receipt = InkReceipt.model_validate(receipt_data)
    signed_receipt = signer.sign_receipt(receipt)

    from inkreceipts import verify_receipt
    verification_result = verify_receipt(signed_receipt.model_dump_json())
    assert verification_result["signature_validity"] == "PASS"

    # Tamper and check failure
    tampered = signed_receipt.model_copy(deep=True)
    tampered.payload.outcome.status = "tampered"
    verification_result_tampered = verify_receipt(tampered.model_dump_json())
    assert verification_result_tampered["signature_validity"] == "FAIL"