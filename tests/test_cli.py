from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from tests.support import load_sdk_submodule, subprocess_env

CLI_BOOTSTRAP = (
    "import sys; "
    f"sys.path.insert(0, {str(Path(__file__).resolve().parents[1] / 'src')!r}); "
    "from inkreceipts.cli import run; "
    "raise SystemExit(run(sys.argv[1:]))"
)


def _cli(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", CLI_BOOTSTRAP, *args],
        cwd=tmp_path,
        env=subprocess_env(tmp_path),
        capture_output=True,
        text=True,
    )


def test_demo_verify_tamper_and_doctor(tmp_path: Path) -> None:
    demo = _cli(tmp_path, "demo", "underwriting", "--out", str(tmp_path / "receipts"))
    assert demo.returncode == 0, demo.stdout + demo.stderr
    assert "Trust level: development" in demo.stdout
    receipt_path = tmp_path / "receipts" / "underwriting-quote.json"
    assert receipt_path.exists()

    verify = _cli(tmp_path, "verify", str(receipt_path))
    assert verify.returncode == 0, verify.stdout + verify.stderr
    assert "Signature validity: PASS" in verify.stdout

    tamper = _cli(tmp_path, "tamper", str(receipt_path), "--set", "outcome.premium=12000.00")
    assert tamper.returncode == 0, tamper.stdout + tamper.stderr
    tampered_path = tmp_path / "receipts" / "underwriting-quote-tampered.json"
    assert tampered_path.exists()

    verify_tampered = _cli(tmp_path, "verify", str(tampered_path))
    assert verify_tampered.returncode == 1, verify_tampered.stdout + verify_tampered.stderr
    assert "Changed path: outcome.premium" in verify_tampered.stdout
    assert "Payload integrity: FAIL" in verify_tampered.stdout

    doctor = _cli(tmp_path, "doctor")
    assert doctor.returncode == 0, doctor.stdout + doctor.stderr
    assert "KEY_READY" in doctor.stdout


def test_issue_schema_and_batch_commands(tmp_path: Path) -> None:
    actor = {"organization": "example-mga", "service": "commercial-underwriter", "model": "contractor-risk-v3"}
    authority = {
        "principal": "example-carrier",
        "permitted_action": "recommend_quote",
        "profile": "da-contractors-2026-04",
        "limit": "1000000.00",
    }
    evidence = [{"kind": "submission", "reference": "submission://SUB-1048", "sha256": "a" * 64}]
    controls = [{"name": "appetite_check", "status": "PASS"}]
    review = {"required": False, "status": "not_required"}
    outcome = {"decision": "quote", "premium": "18420.00", "limit": "1000000.00", "currency": "USD"}
    consequence = {"kind": "quote_issued", "economic_value": "1000000.00", "currency": "USD"}
    for name, payload in {
        "actor.json": actor,
        "authority.json": authority,
        "evidence.json": evidence,
        "controls.json": controls,
        "review.json": review,
        "outcome.json": outcome,
        "consequence.json": consequence,
    }.items():
        (tmp_path / name).write_text(json.dumps(payload), encoding="utf-8")

    receipts_dir = tmp_path / "receipts"
    receipts_dir.mkdir()
    receipt_path = receipts_dir / "issued.json"
    issue = _cli(
        tmp_path,
        "issue",
        "--action",
        "quote",
        "--actor-json",
        str(tmp_path / "actor.json"),
        "--authority-json",
        str(tmp_path / "authority.json"),
        "--evidence-json",
        str(tmp_path / "evidence.json"),
        "--controls-json",
        str(tmp_path / "controls.json"),
        "--review-json",
        str(tmp_path / "review.json"),
        "--outcome-json",
        str(tmp_path / "outcome.json"),
        "--consequence-json",
        str(tmp_path / "consequence.json"),
        "--out",
        str(receipt_path),
    )
    assert issue.returncode == 0, issue.stdout + issue.stderr
    assert receipt_path.exists()

    schema = _cli(tmp_path, "schema", "--name", "receipt")
    assert schema.returncode == 0, schema.stdout + schema.stderr
    assert '"$id": "https://inkreceipts.dev/schema/receipt-v0.1.json"' in schema.stdout

    ai_risk_schema = _cli(tmp_path, "schema", "--name", "ai-risk-profile")
    assert ai_risk_schema.returncode == 0, ai_risk_schema.stdout + ai_risk_schema.stderr
    assert '"$id": "https://inkreceipts.dev/schema/ai-risk-profile-v0.1.json"' in ai_risk_schema.stdout

    validate = _cli(tmp_path, "validate", str(receipt_path))
    assert validate.returncode == 0, validate.stdout + validate.stderr

    verify_batch = _cli(tmp_path, "verify-batch", str(receipts_dir))
    assert verify_batch.returncode == 0, verify_batch.stdout + verify_batch.stderr


def test_verify_chain_command(tmp_path: Path) -> None:
    demo = _cli(tmp_path, "demo", "underwriting", "--out", str(tmp_path / "receipts"))
    assert demo.returncode == 0, demo.stdout + demo.stderr

    chain_path = tmp_path / "receipts" / "underwriting-chain.json"
    result = _cli(tmp_path, "verify-chain", str(chain_path))

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Chain verification: PASS" in result.stdout
    assert "recommendation" in result.stdout


def test_verify_json_output_and_exit_codes(tmp_path: Path) -> None:
    demo = _cli(tmp_path, "demo", "underwriting", "--out", str(tmp_path / "receipts"))
    assert demo.returncode == 0, demo.stdout + demo.stderr

    receipt_path = tmp_path / "receipts" / "underwriting-quote.json"
    result = _cli(tmp_path, "verify", str(receipt_path), "--format", "json")
    assert result.returncode == 0, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    assert payload["report_version"] == "0.1"
    assert payload["checks"]["authority_validity"] == "PASS"
    assert payload["checks"]["evidence_completeness"] == "PASS"
    assert payload["checks"]["institutional_trust"] == "NOT_ESTABLISHED"

    invalid = _cli(tmp_path, "verify", "not-json")
    assert invalid.returncode == 2, invalid.stdout + invalid.stderr


def test_run_maps_internal_errors_to_exit_code_10(monkeypatch) -> None:
    cli = load_sdk_submodule("cli")

    def explode(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(cli, "app", explode)
    assert cli.run([]) == 10
