from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.support import load_sdk, subprocess_env

ROOT = Path(__file__).resolve().parents[1]
ink = load_sdk()


def test_ai_underwriting_referral_example_surfaces_warning_and_tamper_failure(tmp_path: Path) -> None:
    example_dir = ROOT / "examples" / "20_ai_underwriting_referral"
    result = subprocess.run(
        [sys.executable, "main.py", str(tmp_path)],
        cwd=example_dir,
        env=subprocess_env(tmp_path),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    valid = ink.verify(tmp_path / "ai-underwriting-referral.json")
    incomplete = ink.verify(tmp_path / "ai-underwriting-referral-incomplete.json")
    tampered = ink.verify(tmp_path / "ai-underwriting-referral-tampered.json")

    assert valid.status == ink.VerificationStatus.PASS
    assert incomplete.status == ink.VerificationStatus.WARNING
    assert incomplete.evidence_completeness == ink.VerificationStatus.WARNING
    assert any(finding.code == "EVIDENCE_INCOMPLETE" for finding in incomplete.findings)
    assert tampered.status == ink.VerificationStatus.FAIL
    assert any(finding.code == "SIGNED_PAYLOAD_MODIFIED" for finding in tampered.findings)


def test_ai_claims_payment_example_emits_valid_and_invalid_chains(tmp_path: Path) -> None:
    example_dir = ROOT / "examples" / "21_ai_claims_payment"
    result = subprocess.run(
        [sys.executable, "main.py", str(tmp_path)],
        cwd=example_dir,
        env=subprocess_env(tmp_path),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    valid_chain = ink.verify_chain(tmp_path / "claim-payment-chain.json")
    invalid_chain = ink.verify_chain(tmp_path / "claim-payment-chain-invalid.json")

    assert valid_chain.status == ink.VerificationStatus.PASS
    assert invalid_chain.status == ink.VerificationStatus.FAIL
    assert any(finding.code == "IR-CHAIN-002" for finding in invalid_chain.findings)
