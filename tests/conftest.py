from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from tests.support import subprocess_pythonpath

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _force_canonical_packages() -> None:
    """Prefer the canonical src/ packages over legacy repo-root packages."""
    for name in list(sys.modules):
        if not (name == "inkreceipts" or name.startswith("inkreceipts.") or name == "bankabil" or name.startswith("bankabil.")):
            continue
        module = sys.modules.get(name)
        module_file = getattr(module, "__file__", "") or ""
        if module_file and not module_file.startswith(str(SRC)):
            sys.modules.pop(name, None)


_force_canonical_packages()


@pytest.fixture(autouse=True)
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("PYTHONPATH", subprocess_pythonpath())
    monkeypatch.setenv("PYTHONNOUSERSITE", "1")
    os.environ["HOME"] = str(tmp_path)
    os.environ["USERPROFILE"] = str(tmp_path)
