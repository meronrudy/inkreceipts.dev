from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import bankabil
import inkreceipts as ink


ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "PYTHONPATH": str(ROOT)}


class BankabilSmokeTests(unittest.TestCase):
    def test_issue_and_in_memory_verify_receipt(self) -> None:
        receipt = bankabil.Banking.allocate(
            event="AI system recommended capital allocation after risk assessment.",
            invariant="capital-to-risk communication preserves allocable capital geometry",
        )

        report = receipt.verify()

        self.assertEqual(report.status, "PASS")
        self.assertEqual(receipt.command, bankabil.Command.ALLOCATE)

    def test_verify_string_and_bytes_with_signature(self) -> None:
        receipt = bankabil.mock_receipt("loan_decision", seed=42)
        signature = receipt.sign()

        missing_sidecar = bankabil.verify_string(receipt.to_json_str())
        json_report = bankabil.verify_string(receipt.to_json_str(), signature.to_json_str())
        bytes_report = bankabil.verify_bytes(
            receipt.to_json_str().encode("utf-8"),
            signature.to_json_str().encode("utf-8"),
        )

        self.assertEqual(missing_sidecar.status, "FAIL")
        self.assertEqual(json_report.status, "PASS")
        self.assertEqual(bytes_report.status, "PASS")

    def test_demo_function_returns_signed_bundle(self) -> None:
        result = bankabil.demo()

        self.assertEqual(result.report.status, "PASS")
        self.assertEqual(result.next_step, "bankabil replay demo-receipt.json")
        self.assertTrue(result.loop.verify().holonomy_preserved)

    def test_explain_replay_and_doctor(self) -> None:
        receipt = bankabil.mock_receipt("loan_decision", seed=42)
        signature = receipt.sign()
        report = bankabil.verify_receipt(receipt, signature=signature, require_signature=True)

        explanation = bankabil.explain(report)
        replay = bankabil.replay(receipt)
        doctor_report = bankabil.doctor()

        self.assertIn("Ed25519 signature", explanation)
        self.assertIn("bankabil.issue(", replay)
        self.assertIn("bankabil issue", replay)
        self.assertEqual(doctor_report.status, "PASS")

    def test_legacy_unsigned_receipt_is_warning(self) -> None:
        receipt = bankabil.mock_receipt("loan_decision", seed=42)
        legacy_data = receipt.to_json()
        legacy_data["kind"] = "InkReceipt"
        legacy_data["sdk"] = "inkreceipts.dev"
        legacy_data["digest"] = bankabil.receipt_from_dict({**legacy_data, "digest": ""}).digest()

        report = bankabil.verify_string(json.dumps(legacy_data))

        self.assertEqual(report.status, "WARNING")
        self.assertTrue(report.legacy_unsigned)

    def test_bankabil_cli_demo_verify_tamper_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)

            demo = subprocess.run(
                [sys.executable, "-m", "bankabil", "demo", "--out", tmpdir],
                cwd=ROOT,
                env=ENV,
                capture_output=True,
                text=True,
            )
            self.assertEqual(demo.returncode, 0, msg=demo.stdout + demo.stderr)
            self.assertTrue((tmp_path / "demo-receipt.json").exists())
            self.assertTrue((tmp_path / "demo-receipt.sig.json").exists())
            self.assertTrue((tmp_path / "demo-loop.json").exists())
            self.assertIn("bankabil verification: PASS", demo.stdout)
            self.assertIn("bankabil replay demo-receipt.json", demo.stdout)
            self.assertIn("Authority", demo.stdout)
            self.assertIn("Evidence", demo.stdout)
            self.assertIn("Consequence", demo.stdout)

            verify = subprocess.run(
                [sys.executable, "-m", "bankabil", "verify", str(tmp_path / "demo-receipt.json")],
                cwd=ROOT,
                env=ENV,
                capture_output=True,
                text=True,
            )
            self.assertEqual(verify.returncode, 0, msg=verify.stdout + verify.stderr)
            self.assertIn("authentic and unaltered", verify.stdout)

            tamper = subprocess.run(
                [sys.executable, "-m", "bankabil", "tamper", str(tmp_path / "demo-receipt.json")],
                cwd=ROOT,
                env=ENV,
                capture_output=True,
                text=True,
            )
            self.assertEqual(tamper.returncode, 0, msg=tamper.stdout + tamper.stderr)
            self.assertTrue((tmp_path / "demo-receipt-tampered.json").exists())
            self.assertTrue((tmp_path / "demo-receipt-tampered.sig.json").exists())

            verify_tampered = subprocess.run(
                [sys.executable, "-m", "bankabil", "verify", str(tmp_path / "demo-receipt-tampered.json")],
                cwd=ROOT,
                env=ENV,
                capture_output=True,
                text=True,
            )
            self.assertEqual(verify_tampered.returncode, 1, msg=verify_tampered.stdout + verify_tampered.stderr)
            self.assertIn("bankabil verification: FAIL", verify_tampered.stdout)
            self.assertIn("The receipt file was changed after it was created", verify_tampered.stdout)

    def test_inkreceipts_compatibility_api_and_cli(self) -> None:
        self.assertTrue(ink.demo().verify().holonomy_preserved)

        doctor_result = subprocess.run(
            [sys.executable, "-m", "inkreceipts", "doctor"],
            cwd=ROOT,
            env=ENV,
            capture_output=True,
            text=True,
        )
        self.assertEqual(doctor_result.returncode, 0, msg=doctor_result.stdout + doctor_result.stderr)
        self.assertIn("bankabil verification: PASS", doctor_result.stdout)

        flat_demo = subprocess.run(
            [sys.executable, "inkreceipts_flat.py", "demo", "--out", tempfile.mkdtemp()],
            cwd=ROOT,
            env=ENV,
            capture_output=True,
            text=True,
        )
        self.assertEqual(flat_demo.returncode, 0, msg=flat_demo.stdout + flat_demo.stderr)
        self.assertIn("bankabil verification: PASS", flat_demo.stdout)


if __name__ == "__main__":
    unittest.main()
