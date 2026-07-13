from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_core_dependency_boundary() -> None:
    subprocess.run([sys.executable, "scripts/check_core_dependencies.py"], cwd=ROOT, check=True)
