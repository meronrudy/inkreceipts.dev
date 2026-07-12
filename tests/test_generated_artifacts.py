from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from tests.support import subprocess_env


def test_generated_artifacts_are_current() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/generate_docs_artifacts.py", "--check"],
        cwd=ROOT,
        env=subprocess_env(),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
