from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE_MANIFEST = ROOT / "crates" / "inkreceipts-core" / "Cargo.toml"
FORBIDDEN_EXACT = {
    "serde",
    "serde_json",
    "pyo3",
    "http",
    "hyper",
    "reqwest",
    "ureq",
    "tokio",
    "wasmtime",
    "wasmi",
    "extism",
}
FORBIDDEN_PREFIXES = ("pyo3", "serde", "reqwest", "hyper", "tokio", "wasmtime", "wasmi", "extism", "wasi")
DEPENDENCY_TABLES = ("dependencies", "dev-dependencies", "build-dependencies")


def is_forbidden(name: str) -> bool:
    return name in FORBIDDEN_EXACT or name.startswith(FORBIDDEN_PREFIXES)


def iter_manifest_dependency_names(data: dict) -> list[str]:
    names: list[str] = []
    for table_name in DEPENDENCY_TABLES:
        table = data.get(table_name)
        if isinstance(table, dict):
            names.extend(table.keys())

    target = data.get("target")
    if isinstance(target, dict):
        for target_table in target.values():
            if not isinstance(target_table, dict):
                continue
            for table_name in DEPENDENCY_TABLES:
                table = target_table.get(table_name)
                if isinstance(table, dict):
                    names.extend(table.keys())
    return names


def manifest_forbidden_dependencies() -> list[str]:
    with CORE_MANIFEST.open("rb") as handle:
        data = tomllib.load(handle)
    names = iter_manifest_dependency_names(data)
    return sorted({name for name in names if is_forbidden(name)})


def resolved_forbidden_dependencies() -> list[str]:
    result = subprocess.run(
        ["cargo", "tree", "-p", "inkreceipts-core", "--edges", "normal", "--prefix", "none", "--format", "{p}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "cargo tree failed"
        raise RuntimeError(message)

    packages = set()
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        packages.add(stripped.split()[0])
    return sorted(name for name in packages if is_forbidden(name))


def main() -> int:
    manifest_hits = manifest_forbidden_dependencies()
    try:
        resolved_hits = resolved_forbidden_dependencies()
    except RuntimeError as exc:
        print(f"[core-deps] {exc}", file=sys.stderr)
        return 1

    if not manifest_hits and not resolved_hits:
        print("[core-deps] ok")
        return 0

    if manifest_hits:
        print("[core-deps] forbidden dependencies declared in crates/inkreceipts-core/Cargo.toml:", file=sys.stderr)
        for name in manifest_hits:
            print(f"  - {name}", file=sys.stderr)
    if resolved_hits:
        print("[core-deps] forbidden dependencies resolved for inkreceipts-core:", file=sys.stderr)
        for name in resolved_hits:
            print(f"  - {name}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
