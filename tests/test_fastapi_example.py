from __future__ import annotations

import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

import pytest

from tests.support import subprocess_env

ROOT = Path(__file__).resolve().parents[1]


def test_fastapi_example_runs_when_extra_is_installed(tmp_path: Path) -> None:
    if find_spec("fastapi") is None:
        pytest.skip("fastapi extra not installed")

    result = subprocess.run(
        [sys.executable, "main.py", str(tmp_path)],
        cwd=ROOT / "examples" / "10_fastapi_integration",
        env=subprocess_env(tmp_path),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "fastapi-quote.json").exists()
