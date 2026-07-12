from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.support import subprocess_env

ROOT = Path(__file__).resolve().parents[1]


def test_generated_artifacts_are_current() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/generate_docs_artifacts.py", "--check"],
        cwd=ROOT,
        env=subprocess_env(),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
