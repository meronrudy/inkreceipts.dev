from __future__ import annotations

import importlib
import subprocess
import sys
import warnings
from pathlib import Path

from tests.support import subprocess_env

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def _reset_compatibility_modules() -> None:
    for module_name in list(sys.modules):
        if (
            module_name == "bankabil"
            or module_name.startswith("bankabil.")
            or module_name == "inkreceipts"
            or module_name.startswith("inkreceipts.")
        ):
            sys.modules.pop(module_name, None)


def _import_bankabil():
    if str(SRC) in sys.path:
        sys.path.remove(str(SRC))
    sys.path.insert(0, str(SRC))
    return importlib.import_module("bankabil")


def test_first_symbol_access_warns() -> None:
    _reset_compatibility_modules()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        module = _import_bankabil()
    assert caught == []

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        forwarded = module.InkReceipt
    assert forwarded.__name__ == "InkReceipt"
    assert len(caught) == 1
    assert "deprecated" in str(caught[0].message).lower()


def test_prior_import_does_not_suppress_warning() -> None:
    _reset_compatibility_modules()
    if str(SRC) in sys.path:
        sys.path.remove(str(SRC))
    sys.path.insert(0, str(SRC))
    importlib.import_module("inkreceipts")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        module = _import_bankabil()
    assert caught == []

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert module.verify.__name__ == "verify"
    assert len(caught) == 1
    assert "Import from 'inkreceipts' instead." in str(caught[0].message)


def test_warning_occurs_only_once() -> None:
    _reset_compatibility_modules()
    module = _import_bankabil()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert module.InkReceipt.__name__ == "InkReceipt"
        assert module.verify.__name__ == "verify"
        assert module.InkReceipt.__name__ == "InkReceipt"
    assert len(caught) == 1
    assert "deprecated" in str(caught[0].message).lower()


def test_unknown_symbol_raises_attribute_error() -> None:
    _reset_compatibility_modules()
    module = _import_bankabil()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            _ = module.DOES_NOT_EXIST
        except AttributeError as exc:
            assert str(exc) == "module 'bankabil' has no attribute 'DOES_NOT_EXIST'"
        else:  # pragma: no cover - defensive
            raise AssertionError("unknown bankabil attribute unexpectedly resolved")
    assert len(caught) == 1
    assert "deprecated" in str(caught[0].message).lower()


def test_forwarded_symbol_matches_inkreceipts() -> None:
    _reset_compatibility_modules()
    module = _import_bankabil()
    import inkreceipts

    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        assert module.verify is inkreceipts.verify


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
