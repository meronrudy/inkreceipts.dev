from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.support import subprocess_env

ROOT = Path(__file__).resolve().parents[1]


def test_activation_evidence_validator_allows_incomplete_framework() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/validate_activation_evidence.py", "--allow-incomplete"],
        cwd=ROOT,
        env=subprocess_env(),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
