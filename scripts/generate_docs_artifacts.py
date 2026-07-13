from __future__ import annotations

import argparse
import base64
import copy
import difflib
import json
import locale
import os
import site
import subprocess
import sys
import tempfile
import tomllib
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

os.environ.setdefault("TZ", "UTC")
os.environ.setdefault("PYTHONHASHSEED", "0")
try:
    locale.setlocale(locale.LC_ALL, "C")
except locale.Error:  # pragma: no cover
    pass

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DOCS_GENERATED = ROOT / "docs" / "generated"
PUBLIC_GENERATED = ROOT / "public" / "generated"
DATA_GENERATED = ROOT / "data" / "generated"
CANONICAL_FINDING_CODES = ROOT / "data" / "finding-codes.json"
SCHEMAS = ROOT / "schemas"
VERIFIER_PACKAGE = ROOT / "packages" / "verifier-typescript"
VERIFIER_VECTORS = VERIFIER_PACKAGE / "vectors"
HIDDEN_PYTHON_EXPORTS = {"AWSKMSSigner", "AzureKeyVaultSigner", "GoogleCloudKMSSigner", "PKCS11Signer"}
VECTOR_PRIVATE_KEY_BYTES = bytes(range(32))
CLI_BOOTSTRAP = (
    "import pathlib, sys; "
    f"sys.path.insert(0, {str(SRC)!r}); "
    "from inkreceipts.cli import run; "
    "raise SystemExit(run(sys.argv[1:]))"
)


def _import_sdk():
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    import inkreceipts  # type: ignore

    return inkreceipts

def _pythonpath_entries() -> str:
    entries = [str(SRC)]
    for candidate in [*site.getsitepackages(), site.getusersitepackages(), os.environ.get("PYTHONPATH", "")]:
        if not candidate:
            continue
        if os.pathsep in candidate:
            entries.extend(part for part in candidate.split(os.pathsep) if part)
        else:
            entries.append(candidate)
    seen: list[str] = []
    for entry in entries:
        if entry not in seen:
            seen.append(entry)
    return os.pathsep.join(seen)


def _subprocess_env(workdir: Path, extra_env: dict[str, str] | None = None) -> dict[str, str]:
    env = {
        **os.environ,
        "PYTHONPATH": _pythonpath_entries(),
        "HOME": str(workdir),
        "USERPROFILE": str(workdir),
        "NO_COLOR": "1",
        "PYTHONNOUSERSITE": "1",
    }
    if extra_env:
        env.update(extra_env)
    return env


def _run_cli(
    *args: str, expect: int | None = 0, cwd: Path | None = None, extra_env: dict[str, str] | None = None
) -> str:
    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = cwd or Path(tmpdir)
        env = _subprocess_env(workdir, extra_env)
        result = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, *args],
            cwd=workdir,
            env=env,
            capture_output=True,
            encoding="utf-8",
            text=True,
        )
        output = (result.stdout + result.stderr).strip()
        if expect is not None and result.returncode != expect:
            raise RuntimeError(f"command {' '.join(args)} returned {result.returncode}, expected {expect}\n{output}")
        return output + ("\n" if output else "")


def _canonical_json(data: Any) -> str:
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from inkreceipts.core import canonicalize  # type: ignore

    return canonicalize(data).decode("utf-8")


def _top_level_reordered_json(data: dict[str, Any]) -> str:
    ordered = {key: data[key] for key in sorted(data.keys(), reverse=True)}
    return json.dumps(ordered, indent=4, ensure_ascii=False) + "\n"


def _capture_runtime_artifacts() -> dict[str, str]:
    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = Path(tmpdir)
        env = _subprocess_env(workdir)

        demo = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "demo", "underwriting", "--out", "receipts", "--stable-output"],
            cwd=workdir,
            env=env,
            capture_output=True,
            encoding="utf-8",
            text=True,
        )
        if demo.returncode != 0:
            raise RuntimeError(demo.stdout + demo.stderr)

        verify_pass = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "verify", "receipts/underwriting-quote.json", "--stable-output"],
            cwd=workdir,
            env=env,
            capture_output=True,
            encoding="utf-8",
            text=True,
        )
        if verify_pass.returncode != 0:
            raise RuntimeError(verify_pass.stdout + verify_pass.stderr)

        tamper = subprocess.run(
            [
                sys.executable,
                "-c",
                CLI_BOOTSTRAP,
                "tamper",
                "receipts/underwriting-quote.json",
                "--set",
                "outcome.premium=12000.00",
            ],
            cwd=workdir,
            env=env,
            capture_output=True,
            encoding="utf-8",
            text=True,
        )
        if tamper.returncode != 0:
            raise RuntimeError(tamper.stdout + tamper.stderr)

        verify_fail = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "verify", "receipts/underwriting-quote-tampered.json", "--stable-output"],
            cwd=workdir,
            env=env,
            capture_output=True,
            encoding="utf-8",
            text=True,
        )
        if verify_fail.returncode == 0:
            raise RuntimeError("tampered verification unexpectedly passed")

        doctor = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "doctor", "--stable-output"],
            cwd=workdir,
            env=env,
            capture_output=True,
            encoding="utf-8",
            text=True,
        )
        if doctor.returncode != 0:
            raise RuntimeError(doctor.stdout + doctor.stderr)

        return {
            "demo-output.txt": demo.stdout,
            "verify-pass.txt": verify_pass.stdout,
            "verify-fail.txt": verify_fail.stdout,
            "doctor-output.txt": doctor.stdout,
        }


def _public_python_api(ink) -> dict:
    exports = sorted(item for item in getattr(ink, "__all__", []) if item not in HIDDEN_PYTHON_EXPORTS)
    return {
        "version": ink.__version__,
        "exports": exports,
    }


def _public_enums(ink) -> dict[str, list[str]]:
    from inkreceipts.models import EvidenceDisclosure, FindingSeverity, RevocationStatus  # type: ignore

    return {
        "actions": [item.value for item in ink.Action],
        "control_statuses": [item.value for item in ink.ControlStatus],
        "review_statuses": [item.value for item in ink.ReviewStatus],
        "trust_levels": [item.value for item in ink.TrustLevel],
        "verification_statuses": [item.value for item in ink.VerificationStatus],
        "signer_identity_statuses": [item.value for item in ink.SignerIdentityStatus],
        "institutional_trust_statuses": [item.value for item in ink.InstitutionalTrustStatus],
        "revocation_statuses": [item.value for item in RevocationStatus],
        "evidence_disclosure_levels": [item.value for item in EvidenceDisclosure],
        "finding_severities": [item.value for item in FindingSeverity],
    }

def _doctor_checks(ink) -> list[dict[str, str]]:
    report = ink.doctor(context=ink.RenderContext(stable=True))
    return [
        {
            "code": finding.code,
            "status": finding.severity.value,
            "message": finding.message,
        }
        for finding in report.findings
    ]


def _runtime_artifact_manifest(
    cli_help: str, runtime_outputs: dict[str, str], sdk_version: str, doctor_checks: list[dict[str, str]]
) -> dict[str, Any]:
    return {
        "artifact_version": "1",
        "generated_at": f"inkreceipts-{sdk_version}",
        "checks": doctor_checks,
        "environment": {
            "python_version": "runtime-diagnostic",
            "platform": "runtime-diagnostic",
        },
        "cli_help": cli_help,
        "demo_command": "python -m inkreceipts demo underwriting --out receipts",
        "demo_output": runtime_outputs["demo-output.txt"],
        "verify_pass": runtime_outputs["verify-pass.txt"],
        "verify_fail": runtime_outputs["verify-fail.txt"],
        "doctor_output": runtime_outputs["doctor-output.txt"],
    }


def _finding_codes() -> dict[str, list[str]]:
    return json.loads(CANONICAL_FINDING_CODES.read_text(encoding="utf-8"))


def _expected_report(report) -> dict[str, Any]:
    return {
        "structural_validity": report.structural_validity.value,
        "payload_integrity": report.payload_integrity.value,
        "signature_validity": report.signature_validity.value,
        "authority_validity": report.authority_validity.value,
        "evidence_completeness": report.evidence_completeness.value,
        "signer_identity": report.signer_identity_status.value,
        "institutional_trust": report.institutional_trust_status.value,
        "revocation": report.revocation_status.value,
        "trust_level": report.trust_level.value,
        "status": report.status.value,
        "change_paths": [change.path for change in report.changes],
        "finding_codes": sorted({finding.code for finding in report.findings}),
    }


def _expected_chain_report(report) -> dict[str, Any]:
    return {
        "status": report.status.value,
        "verified_order": report.verified_order,
        "finding_codes": sorted({finding.code for finding in report.findings}),
    }


def _expected_disclosure_findings(findings) -> dict[str, Any]:
    severities = {finding.severity.value for finding in findings}
    status = "FAIL" if "FAIL" in severities else "WARNING" if "WARNING" in severities else "PASS"
    return {
        "status": status,
        "finding_codes": sorted({finding.code for finding in findings}),
    }


def _resign_receipt_json(ink, data: dict[str, Any]):
    candidate = copy.deepcopy(data)
    candidate["integrity"] = {}
    return ink.InkReceipt.model_validate(candidate).sign()


class _VectorSigner:
    def __init__(self, ink, timestamp: datetime, *, organization_id: str = "vector-lab", key_id: str | None = None):
        self.ink = ink
        self.timestamp = timestamp
        self.organization_id = organization_id
        self.private_key = Ed25519PrivateKey.from_private_bytes(VECTOR_PRIVATE_KEY_BYTES)
        self.public_key_bytes = self.private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.key_id = key_id or f"ink:key:{organization_id}:development:fixed000001"

    def sign_receipt(self, receipt):
        payload = receipt.signable_payload()
        payload_bytes = _canonical_json(payload).encode("utf-8")
        signature_value = base64.b64encode(self.private_key.sign(payload_bytes)).decode("ascii")
        signature = self.ink.Signature(
            key_id=self.key_id,
            organization_id=self.organization_id,
            environment="development",
            purpose="underwriting_receipt_signing",
            issued_at=self.timestamp,
            trust_level=self.ink.TrustLevel.DEVELOPMENT,
            public_key=base64.b64encode(self.public_key_bytes).decode("ascii"),
            value=signature_value,
        )
        integrity = receipt.integrity.model_copy(
            update={
                "payload_sha256": sha256(payload_bytes).hexdigest(),
                "signature": signature,
                "signed_payload": payload,
            }
        )
        return receipt.model_copy(update={"integrity": integrity})


def _freeze_signed_receipt(ink, data: dict[str, Any], *, receipt_id: str, timestamp: datetime, signer):
    candidate = copy.deepcopy(data)
    candidate["receipt_id"] = receipt_id
    candidate["timestamp"] = timestamp.isoformat()
    candidate["integrity"] = {}
    signed = signer.sign_receipt(ink.InkReceipt.model_validate(candidate))
    signature = signed.integrity.signature
    if signature is None:
        return signed
    return signed.model_copy(
        update={
            "integrity": signed.integrity.model_copy(
                update={
                    "signature": signature.model_copy(
                        update={
                            "issued_at": timestamp,
                            "expires_at": signature.expires_at,
                        }
                    )
                }
            )
        }
    )


def _conformance_vectors(ink) -> dict[str, Any]:
    fixed_timestamp = datetime(2026, 7, 11, 0, 0, tzinfo=UTC)
    signer = _VectorSigner(ink, fixed_timestamp)
    other_signer = _VectorSigner(
        ink,
        fixed_timestamp,
        organization_id="other-development",
        key_id="ink:key:other-development:development:fixed000001",
    )
    recommendation = _freeze_signed_receipt(
        ink,
        ink.mock_receipt("recommendation").to_json(),
        receipt_id="ir_vector_recommendation",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    referral = _freeze_signed_receipt(
        ink,
        ink.referral(
            trigger="project_value_above_authority_limit",
            destination="senior-underwriter",
            actor=recommendation.actor,
            authority=recommendation.authority,
            evidence=recommendation.evidence,
            controls=recommendation.controls,
            review=recommendation.review,
            parents=[recommendation],
        ).to_json(),
        receipt_id="ir_vector_referral",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    override = _freeze_signed_receipt(
        ink,
        ink.override(
            prior_receipt=referral,
            reviewer="underwriter-218",
            reason_code="verified_mitigation",
            actor=referral.actor,
            authority=referral.authority,
            evidence=referral.evidence,
            controls=referral.controls,
        ).to_json(),
        receipt_id="ir_vector_override",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    base_quote_json = ink.mock_receipt("quote").to_json()
    base_quote_json["parents"] = [override.as_parent().model_dump(mode="json")]
    base_quote = _freeze_signed_receipt(
        ink,
        base_quote_json,
        receipt_id="ir_vector_quote",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    base_quote_json = base_quote.to_json()
    bound = _freeze_signed_receipt(
        ink,
        ink.bind(
            quote_receipt=base_quote,
            binding_authority="BA-2026-04",
            subjectivities=["signed_application"],
            actor=base_quote.actor,
            authority=base_quote.authority,
            evidence=base_quote.evidence,
            controls=base_quote.controls,
            review=base_quote.review,
        ).to_json(),
        receipt_id="ir_vector_bind",
        timestamp=fixed_timestamp,
        signer=signer,
    )

    quote_case_json = base_quote.to_json_str() + "\n"
    reordered_case_json = _top_level_reordered_json(base_quote_json)

    unicode_json = copy.deepcopy(base_quote_json)
    unicode_json["actor"]["organization"] = "mga-renovación"
    unicode_json["actor"]["model"] = "contratista-riesgo-ñ"
    unicode_receipt = _freeze_signed_receipt(
        ink,
        unicode_json,
        receipt_id="ir_vector_unicode",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    unicode_case_json = unicode_receipt.to_json_str() + "\n"

    expired_json = copy.deepcopy(base_quote_json)
    expired_json["integrity"]["signature"]["expires_at"] = "2020-01-01T00:00:00+00:00"
    expired_receipt = ink.InkReceipt.model_validate(expired_json)
    expired_case_json = expired_receipt.to_json_str() + "\n"

    tampered_json = copy.deepcopy(base_quote_json)
    tampered_json["outcome"]["premium"] = "12000.00"
    tampered_case_json = json.dumps(tampered_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    partial_json = copy.deepcopy(base_quote_json)
    partial_json["integrity"] = {}
    partial_json.pop("outcome", None)
    partial_case_json = json.dumps(partial_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    missing_evidence_json = copy.deepcopy(base_quote_json)
    missing_evidence_json["integrity"] = {}
    missing_evidence_json["evidence"] = []
    missing_evidence_case_json = json.dumps(missing_evidence_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    missing_controls_json = copy.deepcopy(base_quote_json)
    missing_controls_json["integrity"] = {}
    missing_controls_json["controls"] = []
    missing_controls_case_json = json.dumps(missing_controls_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    unsupported_profile_json = copy.deepcopy(base_quote_json)
    unsupported_profile_json["integrity"] = {}
    unsupported_profile_json["profile"] = "unsupported-profile-v9"
    unsupported_profile_case_json = json.dumps(unsupported_profile_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    invalid_geo_coordinate_json = copy.deepcopy(base_quote_json)
    invalid_geo_coordinate_json["integrity"] = {}
    invalid_geo_coordinate_json["geospatial"]["points"]["insured_location"]["latitude"] = 91
    invalid_geo_coordinate_case_json = (
        json.dumps(invalid_geo_coordinate_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )

    invalid_geo_reference_json = copy.deepcopy(base_quote_json)
    invalid_geo_reference_json["integrity"] = {}
    invalid_geo_reference_json["geospatial"]["calculations"][0]["to_point_id"] = "missing-point"
    invalid_geo_reference_case_json = (
        json.dumps(invalid_geo_reference_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )

    invalid_geo_path_json = copy.deepcopy(base_quote_json)
    invalid_geo_path_json["integrity"] = {}
    invalid_geo_path_json["geospatial"]["calculations"] = [
        {
            "kind": "path_length",
            "point_ids": ["insured_location"],
            "segment_distances_m": [],
            "total_distance_m": 0,
        }
    ]
    invalid_geo_path_case_json = json.dumps(invalid_geo_path_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    invalid_geo_radius_json = copy.deepcopy(base_quote_json)
    invalid_geo_radius_json["integrity"] = {}
    invalid_geo_radius_json["geospatial"]["calculations"] = [
        {
            "kind": "radius_check",
            "center_point_id": "insured_location",
            "target_point_id": "hazard_location",
            "radius_m": -5,
            "distance_m": 10,
            "within_radius": "yes",
        }
    ]
    invalid_geo_radius_case_json = (
        json.dumps(invalid_geo_radius_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )

    unsupported_geo_kind_json = copy.deepcopy(base_quote_json)
    unsupported_geo_kind_json["integrity"] = {}
    unsupported_geo_kind_json["geospatial"]["calculations"] = [{"kind": "rhumb_line"}]
    unsupported_geo_kind_case_json = (
        json.dumps(unsupported_geo_kind_json, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )

    ai_risk_receipt = _freeze_signed_receipt(
        ink,
        ink.payment_recommendation(
            claim_id="CLM-2041",
            recommendation="approve_payment",
            actor=ink.Actor(
                organization="lloyds-claims-service",
                service="claims-payment-assistant",
                model="claims-assistant",
                environment="production",
                model_provider="openai",
                model_family="gpt-5",
                model_version="2026-07",
                agent_framework="inkreceipts-demo",
                policy_version="claims-payment-2026-07",
                instruction_set_reference="policy://claims/payment-assistant/v1",
            ),
            authority=ink.Authority(
                principal="claims-tpa",
                permitted_action="payment",
                profile="lloyds-claims-payment-2026",
                limit=Decimal("25000.00"),
                approval_required=True,
                authority_source="claims://delegated-authority/2026",
                human_override_state="available",
            ),
            evidence=[
                ink.Evidence(
                    kind="claim-file",
                    reference="claim://CLM-2041",
                    sha256="c" * 64,
                    media_type="application/json",
                    classification="restricted",
                    retrieval_source="claims-api",
                    provenance="claim-handler-upload",
                ),
                ink.Evidence(
                    kind="policy-wording",
                    reference="policy://wording/2026/home",
                    sha256="d" * 64,
                    media_type="application/pdf",
                    classification="restricted",
                    retrieval_source="policy-repository",
                    provenance="document-store",
                ),
            ],
            controls=[
                ink.Control(
                    name="fraud-screen",
                    status=ink.ControlStatus.PASS,
                    detail="No fraud indicators detected by the configured claims screen.",
                    configured=True,
                    invoked=True,
                    attestation_state="self_attested",
                ),
                ink.Control(
                    name="authority-threshold-check",
                    status=ink.ControlStatus.PASS,
                    detail="Recommended payment remains within delegated claims authority.",
                    configured=True,
                    invoked=True,
                    attestation_state="self_attested",
                ),
            ],
            review=ink.Review(
                required=True,
                status=ink.ReviewStatus.COMPLETED,
                reviewer="claims-manager-07",
                reason_code="human-claims-approval",
                summary="Human manager approved the payment recommendation before execution.",
            ),
            consequence=ink.Consequence(
                kind="payment_recommended",
                economic_value=Decimal("12000.00"),
                summary="Assistant recommended payment pending human approval.",
                operational_consequence="payment queued for approval",
            ),
            exposure=ink.Exposure(
                affected_asset="domestic-property-claim",
                affected_party="insured://homeowner-2041",
                economic_value=Decimal("12000.00"),
                reversibility="reversible-before-payment",
                potential_severity_band="medium",
                jurisdiction="UK",
            ),
            uncertainty=ink.Uncertainty(
                confidence=0.81,
                missing_evidence=[],
                model_disagreement="minor variance between fraud score and policy extraction confidence",
                out_of_distribution=False,
                unresolved_ambiguity="Subrogation path remains open after payment.",
            ),
            dependencies=ink.DependencyContext(
                model_provider="openai",
                cloud_provider="azure",
                region="uksouth",
                identity_provider="entra-id",
                retrieval_corpus="claims-manual-2026",
                policy_engine="rules://claims/payment/v1",
                external_tools=["fraud-screen", "policy-parser"],
            ),
        ).to_json(),
        receipt_id="ir_vector_ai_risk_payment_recommendation",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    ai_risk_case_json = ai_risk_receipt.to_json_str() + "\n"

    single_receipt_cases: list[dict[str, Any]] = []
    for case_id, description, receipt_json in [
        ("quote-pass", "Deterministic quote receipt with decimal underwriting values.", quote_case_json),
        (
            "quote-order-whitespace-pass",
            "Equivalent quote receipt with reordered top-level properties and extra whitespace.",
            reordered_case_json,
        ),
        (
            "unicode-pass",
            "Receipt with Unicode actor fields that must canonicalize identically across languages.",
            unicode_case_json,
        ),
        (
            "expired-metadata-warning",
            "Receipt with expired signer metadata that should warn without failing signature validity.",
            expired_case_json,
        ),
        (
            "ai-risk-pass",
            "AI-risk payment recommendation receipt verifies under the published AI-risk profile.",
            ai_risk_case_json,
        ),
        (
            "tampered-fail",
            "Observed payload mutation must fail integrity and signature verification.",
            tampered_case_json,
        ),
        (
            "missing-required-field-fail",
            "Receipt missing an outcome must fail structurally without crashing the verifier.",
            partial_case_json,
        ),
        (
            "missing-evidence-fail",
            "Receipt with no evidence entries must fail structural validation.",
            missing_evidence_case_json,
        ),
        (
            "missing-controls-fail",
            "Receipt with no control results must fail structural validation.",
            missing_controls_case_json,
        ),
        (
            "unsupported-profile-fail",
            "Receipt with an unsupported profile name must fail deterministically.",
            unsupported_profile_case_json,
        ),
        (
            "geo-invalid-coordinate-fail",
            "Receipt with out-of-range WGS84 coordinates must fail structural geospatial validation.",
            invalid_geo_coordinate_case_json,
        ),
        (
            "geo-unknown-point-reference-fail",
            "Receipt with a geospatial calculation referencing a missing point id must fail deterministically.",
            invalid_geo_reference_case_json,
        ),
        (
            "geo-invalid-path-fail",
            "Receipt with a malformed path-length geospatial calculation must fail structural validation.",
            invalid_geo_path_case_json,
        ),
        (
            "geo-invalid-radius-fail",
            "Receipt with a malformed radius-check geospatial calculation must fail structural validation.",
            invalid_geo_radius_case_json,
        ),
        (
            "geo-unsupported-kind-fail",
            "Receipt with an unsupported geospatial calculation kind must fail structural validation.",
            unsupported_geo_kind_case_json,
        ),
    ]:
        parsed = json.loads(receipt_json)
        report = ink.verify_string(receipt_json)
        signed_payload = parsed["integrity"].get("signed_payload") or {
            key: value for key, value in parsed.items() if key != "integrity"
        }
        single_receipt_cases.append(
            {
                "id": case_id,
                "description": description,
                "receipt_json": receipt_json,
                "expected": {
                    **_expected_report(report),
                    "signed_payload_canonical_json": _canonical_json(signed_payload),
                    "signed_payload_sha256": parsed["integrity"].get("payload_sha256", ""),
                },
            }
        )

    wrong_signer_referral = _freeze_signed_receipt(
        ink,
        ink.referral(
            trigger="project_value_above_authority_limit",
            destination="senior-underwriter",
            actor=recommendation.actor,
            authority=recommendation.authority,
            evidence=recommendation.evidence,
            controls=recommendation.controls,
            review=recommendation.review,
            parents=[recommendation],
        ).to_json(),
        receipt_id="ir_vector_wrong_signer_referral",
        timestamp=fixed_timestamp,
        signer=other_signer,
    )
    missing_parent_quote_json = base_quote.to_json()
    missing_parent_quote_json["parents"][0]["receipt_id"] = "missing-parent"
    missing_parent_quote = ink.InkReceipt.model_validate(missing_parent_quote_json)
    mismatched_digest_override_json = override.to_json()
    mismatched_digest_override_json["parents"][0]["sha256"] = "0" * 64
    mismatched_digest_override = ink.InkReceipt.model_validate(mismatched_digest_override_json)
    sequence_gap_bind = _freeze_signed_receipt(
        ink,
        ink.bind(
            quote_receipt=recommendation,
            binding_authority="BA-2026-04",
            subjectivities=["signed_application"],
            actor=recommendation.actor,
            authority=recommendation.authority,
            evidence=recommendation.evidence,
            controls=recommendation.controls,
            review=recommendation.review,
        ).to_json(),
        receipt_id="ir_vector_sequence_gap_bind",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    invalid_authority_quote_json = base_quote.to_json()
    invalid_authority_quote_json["authority"]["principal"] = "different-carrier"
    invalid_authority_quote = ink.InkReceipt.model_validate(invalid_authority_quote_json)
    unsupported_profile_quote_json = base_quote.to_json()
    unsupported_profile_quote_json["profile"] = "unsupported-profile"
    unsupported_profile_quote = ink.InkReceipt.model_validate(unsupported_profile_quote_json)

    chain_cases: list[dict[str, Any]] = []
    for case_id, description, receipts in [
        (
            "workflow-pass",
            "Recommendation, referral, override, quote, and bind verify as a consequential underwriting chain.",
            [recommendation, referral, override, base_quote, bound],
        ),
        (
            "missing-parent-fail",
            "A quote that references a missing parent must fail chain verification.",
            [missing_parent_quote],
        ),
        (
            "reordering-fail",
            "A child that appears before its parent must fail chain ordering validation.",
            [base_quote, override],
        ),
        (
            "mismatched-digest-fail",
            "A parent digest mismatch must be reported distinctly.",
            [recommendation, referral, mismatched_digest_override],
        ),
        (
            "sequence-gap-fail",
            "A bind linked directly to a recommendation must fail expected sequencing.",
            [recommendation, sequence_gap_bind],
        ),
        (
            "wrong-signer-fail",
            "A signer organization change across the chain must produce its own finding.",
            [recommendation, wrong_signer_referral],
        ),
        (
            "invalid-authority-fail",
            "Authority continuity breaks must be reported independently from sequencing.",
            [override, invalid_authority_quote],
        ),
        (
            "unsupported-profile-fail",
            "Unsupported profile names must be rejected during chain verification.",
            [override, unsupported_profile_quote],
        ),
    ]:
        report = ink.verify_chain(receipts)
        chain_cases.append(
            {
                "id": case_id,
                "description": description,
                "receipts_json": [receipt.to_json_str() + "\n" for receipt in receipts],
                "expected": _expected_chain_report(report),
            }
        )

    disclosed_receipt = _freeze_signed_receipt(
        ink,
        base_quote.disclose(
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
        ).to_json(),
        receipt_id=f"{base_quote.receipt_id}_public",
        timestamp=fixed_timestamp,
        signer=signer,
    )
    disclosure_manifest = ink.create_disclosure_manifest(
        base_quote,
        disclosed_receipt,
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
    tampered_manifest = disclosure_manifest.model_copy(update={"source_sha256": "0" * 64})
    disclosure_cases: list[dict[str, Any]] = []
    for case_id, description, manifest in [
        (
            "disclosure-pass",
            (
                "A restricted disclosure manifest preserves source and derived digest "
                "binding with minimal lineage metadata."
            ),
            disclosure_manifest,
        ),
        (
            "source-digest-mismatch-fail",
            "A disclosure manifest with the wrong source digest must fail verification.",
            tampered_manifest,
        ),
    ]:
        findings = ink.verify_disclosure_manifest(base_quote, disclosed_receipt, manifest)
        disclosure_cases.append(
            {
                "id": case_id,
                "description": description,
                "original_receipt_json": base_quote.to_json_str() + "\n",
                "disclosed_receipt_json": disclosed_receipt.to_json_str() + "\n",
                "manifest_json": json.dumps(manifest.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
                "expected": _expected_disclosure_findings(findings),
            }
        )

    return {
        "artifact_version": "1",
        "generated_at": f"inkreceipts-{ink.__version__}",
        "canonicalization": "RFC8785-JCS",
        "signature_algorithm": "Ed25519",
        "single_receipt_cases": single_receipt_cases,
        "chain_cases": chain_cases,
        "disclosure_cases": disclosure_cases,
    }


def _version_matrix() -> dict:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = pyproject["project"]
    classifiers = [
        item for item in project.get("classifiers", []) if item.startswith("Programming Language :: Python :: 3.")
    ]
    return {
        "package": project["name"],
        "version": project["version"],
        "requires_python": project["requires-python"],
        "supported_python": [item.rsplit("::", 1)[-1].strip() for item in classifiers],
    }


def _render() -> dict[Path, str]:
    ink = _import_sdk()
    DOCS_GENERATED.mkdir(parents=True, exist_ok=True)
    PUBLIC_GENERATED.mkdir(parents=True, exist_ok=True)
    DATA_GENERATED.mkdir(parents=True, exist_ok=True)
    SCHEMAS.mkdir(parents=True, exist_ok=True)
    VERIFIER_VECTORS.mkdir(parents=True, exist_ok=True)

    artifacts: dict[Path, str] = {}
    cli_help = _run_cli("--help")
    artifacts[DOCS_GENERATED / "cli-help.txt"] = cli_help
    artifacts[PUBLIC_GENERATED / "cli-help.txt"] = cli_help
    runtime_outputs = _capture_runtime_artifacts()
    doctor_checks = _doctor_checks(ink)
    for name, content in runtime_outputs.items():
        artifacts[DOCS_GENERATED / name] = content
        artifacts[PUBLIC_GENERATED / name] = content
    receipt_schema = json.dumps(ink.receipt_schema(), indent=2, sort_keys=True) + "\n"
    underwriting_profile_schema = json.dumps(ink.underwriting_profile_schema(), indent=2, sort_keys=True) + "\n"
    ai_risk_profile_schema = json.dumps(ink.ai_risk_profile_schema(), indent=2, sort_keys=True) + "\n"
    artifacts[PUBLIC_GENERATED / "receipt-v0.1.json"] = receipt_schema
    artifacts[PUBLIC_GENERATED / "underwriting-profile-v0.1.json"] = underwriting_profile_schema
    artifacts[PUBLIC_GENERATED / "ai-risk-profile-v0.1.json"] = ai_risk_profile_schema
    artifacts[SCHEMAS / "receipt-v0.1.json"] = receipt_schema
    artifacts[SCHEMAS / "underwriting-profile-v0.1.json"] = underwriting_profile_schema
    artifacts[SCHEMAS / "ai-risk-profile-v0.1.json"] = ai_risk_profile_schema
    artifacts[DATA_GENERATED / "python-api.json"] = json.dumps(_public_python_api(ink), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "finding-codes.json"] = json.dumps(_finding_codes(), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "version-matrix.json"] = json.dumps(_version_matrix(), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "public-enums.json"] = json.dumps(_public_enums(ink), indent=2, sort_keys=True) + "\n"
    artifacts[DOCS_GENERATED / "python-api.json"] = artifacts[DATA_GENERATED / "python-api.json"]
    artifacts[DOCS_GENERATED / "finding-codes.json"] = artifacts[DATA_GENERATED / "finding-codes.json"]
    artifacts[DOCS_GENERATED / "version-matrix.json"] = artifacts[DATA_GENERATED / "version-matrix.json"]
    artifacts[DATA_GENERATED / "runtime-artifacts.json"] = (
        json.dumps(
            _runtime_artifact_manifest(cli_help, runtime_outputs, ink.__version__, doctor_checks),
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    artifacts[VERIFIER_VECTORS / "conformance-vectors.json"] = (
        json.dumps(
            _conformance_vectors(ink),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n"
    )
    return artifacts


def _check(artifacts: dict[Path, str]) -> int:
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_root = Path(tmpdir)
        temp_artifacts: dict[Path, str] = {}
        for path, content in artifacts.items():
            relative_path = path.relative_to(ROOT)
            temp_path = temp_root / relative_path
            temp_path.parent.mkdir(parents=True, exist_ok=True)
            temp_path.write_text(content, encoding="utf-8", newline="\n")
            temp_artifacts[temp_path] = content

    mismatches: list[str] = []
    for path, content in artifacts.items():
        if not path.exists():
            mismatches.append(f"missing generated artifact: {path}")
            continue
        current = path.read_text(encoding="utf-8")
        if current != content:
            diff = "".join(
                difflib.unified_diff(
                    current.splitlines(True),
                    content.splitlines(True),
                    fromfile=f"{path} (current)",
                    tofile=f"{(temp_root / path.relative_to(ROOT))} (generated)",
                    n=1,
                )
            )
            mismatches.append(f"generated artifact drift: {path}\n{diff[:2000]}")
    if mismatches:
        print("\n".join(mismatches), file=sys.stderr)
        return 1
    print("generated artifacts: PASS")
    return 0


def _write(artifacts: dict[Path, str]) -> int:
    for path, content in artifacts.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_name(f"{path.name}.tmp")
        tmp_path.write_text(content, encoding="utf-8", newline="\n")
        tmp_path.replace(path)
    print("generated artifacts: updated")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate proof-carrying documentation artifacts.")
    parser.add_argument("--check", action="store_true", help="Check current generated artifacts for drift.")
    args = parser.parse_args()
    artifacts = _render()
    return _check(artifacts) if args.check else _write(artifacts)


if __name__ == "__main__":
    raise SystemExit(main())
