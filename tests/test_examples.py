from __future__ import annotations

import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

from tests.support import subprocess_env

ROOT = Path(__file__).resolve().parents[1]

EXAMPLES = [
    "00_five_minute_proof",
    "01_recommendation",
    "02_straight_through_quote",
    "03_referral",
    "04_override",
    "05_bind",
    "06_complete_chain",
    "07_targeted_tamper",
    "08_batch_verification",
    "09_redacted_external_receipt",
    "10_fastapi_integration",
    "20_ai_underwriting_referral",
    "21_ai_claims_payment",
]


def test_examples_run_and_write_artifacts(tmp_path: Path) -> None:
    for name in EXAMPLES:
        if name == "10_fastapi_integration" and find_spec("fastapi") is None:
            continue
        example_dir = ROOT / "examples" / name
        result = subprocess.run(
            [sys.executable, "main.py", str(tmp_path / name)],
            cwd=example_dir,
            env=subprocess_env(tmp_path),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"{name}\n{result.stdout}\n{result.stderr}"
        assert any((tmp_path / name).glob("*.json")), f"{name} did not produce JSON artifacts"
