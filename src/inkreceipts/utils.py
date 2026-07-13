from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utc_now() -> datetime:
    return datetime.now(UTC)


def path_exists(path: Path) -> bool:
    try:
        return path.exists()
    except OSError:
        return False


def json_dumps(data: Any) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)


def parse_json_input(value: str) -> Any:
    path = Path(value)
    if path_exists(path):
        return json.loads(path.read_text(encoding="utf-8"))
    return json.loads(value)


def set_path_value(data: dict[str, Any], path: str, value: Any) -> dict[str, Any]:
    current: Any = data
    parts = path.split(".")
    for part in parts[:-1]:
        current = current.setdefault(part, {})
        if not isinstance(current, dict):
            raise ValueError(f"path {path!r} crosses a non-object segment")
    current[parts[-1]] = value
    return data


def parse_cli_value(value: str) -> Any:
    lowered = value.lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    if lowered == "null":
        return None
    if (value.startswith("{") and value.endswith("}")) or (value.startswith("[") and value.endswith("]")):
        return json.loads(value)
    if value.startswith('"') and value.endswith('"'):
        return json.loads(value)
    return value


def compare_values(signed: Any, observed: Any, prefix: str = "") -> list[tuple[str, Any, Any]]:
    if isinstance(signed, dict) and isinstance(observed, dict):
        changes: list[tuple[str, Any, Any]] = []
        keys = sorted(set(signed) | set(observed))
        for key in keys:
            path = f"{prefix}.{key}" if prefix else key
            if key not in signed:
                changes.append((path, None, observed[key]))
                continue
            if key not in observed:
                changes.append((path, signed[key], None))
                continue
            changes.extend(compare_values(signed[key], observed[key], path))
        return changes
    if isinstance(signed, list) and isinstance(observed, list):
        changes = []
        size = max(len(signed), len(observed))
        for index in range(size):
            path = f"{prefix}[{index}]"
            signed_value = signed[index] if index < len(signed) else None
            observed_value = observed[index] if index < len(observed) else None
            changes.extend(compare_values(signed_value, observed_value, path))
        return changes
    if signed != observed:
        return [(prefix, signed, observed)]
    return []


def count_lines(path: str | Path) -> int:
    return len(Path(path).read_text(encoding="utf-8").splitlines())
