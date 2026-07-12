from __future__ import annotations

import json
from datetime import UTC, datetime
from decimal import Decimal

from tests.support import load_sdk, load_sdk_submodule

ink = load_sdk()
exit_codes = load_sdk_submodule("exit_codes")
payload_digest = load_sdk_submodule("crypto").payload_digest


def test_mock_receipt_verify_and_profile() -> None:
    receipt = ink.mock_receipt("quote")
    report = receipt.verify()

    assert report.status == ink.VerificationStatus.PASS
    assert report.authority_validity == ink.VerificationStatus.PASS
    assert report.evidence_completeness == ink.VerificationStatus.PASS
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

    manifest = ink.create_disclosure_manifest(
        receipt,
        public_receipt,
        include=[
            "receipt_id",
            "action",
            "actor.organization",
            "authority",
            "controls",
            "review",
            "outcome",
            "consequence",
        ],
    )
    findings = ink.verify_disclosure_manifest(receipt, public_receipt, manifest)
    assert findings[0].severity == ink.FindingSeverity.PASS
    assert manifest.lineage.source_parent_count == len(receipt.parents)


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
    assert report.authority_validity == ink.VerificationStatus.UNAVAILABLE
    assert report.evidence_completeness == ink.VerificationStatus.UNAVAILABLE


def test_expired_signer_metadata_warns_without_invalidating_signature() -> None:
    receipt = ink.mock_receipt("quote")
    signature = receipt.integrity.signature
    assert signature is not None
    expired_receipt = receipt.model_copy(
        deep=True,
        update={
            "integrity": receipt.integrity.model_copy(
                update={
                    "signature": signature.model_copy(
                        update={"expires_at": datetime(2020, 1, 1, tzinfo=UTC)}
                    )
                }
            )
        },
    )

    report = expired_receipt.verify()

    assert report.signature_validity == ink.VerificationStatus.PASS
    assert report.revocation_status == ink.RevocationStatus.EXPIRED
    assert report.status == ink.VerificationStatus.WARNING
    assert any(finding.code == "SIGNER_METADATA_EXPIRED" for finding in report.findings)


def test_verification_report_output_shape() -> None:
    receipt = ink.mock_receipt("quote")
    output = receipt.verify().to_output_dict()

    assert output["report_version"] == "0.1"
    assert output["checks"]["authority_validity"] == "PASS"
    assert output["checks"]["evidence_completeness"] == "PASS"


def test_unsupported_profile_and_profile_mismatch_are_detected(tmp_path) -> None:
    receipt = ink.mock_receipt("quote")

    unsupported = receipt.model_copy(update={"profile": "unsupported-profile-v9"})
    unsupported_report = unsupported.verify()
    assert unsupported_report.schema_validity == ink.VerificationStatus.FAIL
    assert any(finding.code == "UNSUPPORTED_PROFILE" for finding in unsupported_report.findings)
    assert exit_codes.verification_exit_code(unsupported_report) == int(exit_codes.ExitCode.UNSUPPORTED_PROFILE)

    mismatch = receipt.model_copy(update={"profile": "underwriting-bind-v1"})
    mismatch_report = mismatch.verify()
    assert mismatch_report.schema_validity == ink.VerificationStatus.FAIL
    assert any(finding.code == "PROFILE_MISMATCH" for finding in mismatch_report.findings)
    assert exit_codes.verification_exit_code(mismatch_report) == int(exit_codes.ExitCode.SCHEMA_INVALID)

    unsupported_path = tmp_path / "unsupported.json"
    unsupported.write_json(unsupported_path)
    validation_result = ink.validate(unsupported_path)
    assert validation_result[0][1] is False
    assert validation_result[0][2].startswith("unsupported profile")
