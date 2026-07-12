from __future__ import annotations

import importlib
import os
import subprocess
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

from tests.support import subprocess_env


def test_bankabil_import_warns_and_forwards() -> None:
    sys.path.insert(0, str(SRC))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        module = importlib.import_module("bankabil")
    assert any("deprecated" in str(item.message).lower() for item in caught)
    assert module.InkReceipt.__name__ == "InkReceipt"


def test_bankabil_cli_warns(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "bankabil", "--version"],
        cwd=tmp_path,
        env=subprocess_env(tmp_path),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "DEPRECATION" in result.stderr
