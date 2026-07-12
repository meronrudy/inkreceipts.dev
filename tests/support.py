from __future__ import annotations

import importlib
import importlib.util
import os
import site
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PACKAGE_ROOT = SRC / "inkreceipts"
ALIAS = "inkreceipts_src"


def subprocess_pythonpath() -> str:
    entries = [str(SRC), *site.getsitepackages(), site.getusersitepackages()]
    existing = os.environ.get("PYTHONPATH")
    if existing:
        entries.extend(part for part in existing.split(os.pathsep) if part)

    unique: list[str] = []
    for entry in entries:
        if entry not in unique:
            unique.append(entry)
    return os.pathsep.join(unique)


def subprocess_env(tmp_home: Path | None = None, **extra: str) -> dict[str, str]:
    env = {
        **os.environ,
        "PYTHONPATH": subprocess_pythonpath(),
        "PYTHONNOUSERSITE": "1",
    }
    if tmp_home is not None:
        env["HOME"] = str(tmp_home)
        env["USERPROFILE"] = str(tmp_home)
    env.update(extra)
    return env


def load_sdk():
    module = sys.modules.get(ALIAS)
    if module is not None:
        return module

    spec = importlib.util.spec_from_file_location(
        ALIAS,
        PACKAGE_ROOT / "__init__.py",
        submodule_search_locations=[str(PACKAGE_ROOT)],
    )
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError("unable to load canonical inkreceipts package")
    module = importlib.util.module_from_spec(spec)
    sys.modules[ALIAS] = module
    spec.loader.exec_module(module)
    return module


def load_sdk_submodule(name: str):
    load_sdk()
    return importlib.import_module(f"{ALIAS}.{name}")
