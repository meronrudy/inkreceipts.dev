from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "data" / "finding-codes.json"
SOURCE_ROOT = ROOT / "src" / "inkreceipts"
CODE_PATTERN = re.compile(r'code="([^"]+)"')


def test_finding_code_registry_matches_emitted_codes() -> None:
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    emitted_codes = set()
    for path in SOURCE_ROOT.rglob("*.py"):
        emitted_codes.update(CODE_PATTERN.findall(path.read_text(encoding="utf-8")))

    assert set(registry) == emitted_codes


def test_finding_code_registry_entries_are_complete() -> None:
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    for code, entry in registry.items():
        assert entry["category"], code
        assert entry["default_severity"] in {"PASS", "WARNING", "FAIL"}, code
        assert entry["normative_meaning"], code
        assert isinstance(entry["required_fields"], list), code
