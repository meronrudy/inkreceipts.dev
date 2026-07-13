from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _require(path: Path, errors: list[str]) -> None:
    if not path.exists():
        errors.append(f"missing required artifact: {path.relative_to(ROOT)}")


def main() -> int:
    errors: list[str] = []

    result = subprocess.run(
        [sys.executable, "scripts/generate_docs_artifacts.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        errors.append(result.stderr.strip() or result.stdout.strip() or "generated artifact drift")

    required = [
        ROOT / "docs" / "generated" / "demo-output.txt",
        ROOT / "docs" / "generated" / "verify-pass.txt",
        ROOT / "docs" / "generated" / "verify-fail.txt",
        ROOT / "docs" / "generated" / "doctor-output.txt",
        ROOT / "public" / "generated" / "ink_receipt.v2.json",
        ROOT / "public" / "generated" / "ink_manifest.v2.json",
        ROOT / "public" / "generated" / "ink_policy.v1.json",
        ROOT / "public" / "generated" / "ink_plugin_manifest.v1.json",
    ]
    for path in required:
        _require(path, errors)

    schema = json.loads((ROOT / "docs" / "generated" / "python-api.json").read_text(encoding="utf-8")) if (ROOT / "docs" / "generated" / "python-api.json").exists() else {}
    if schema.get("version") != "0.6.0":
        errors.append("docs/generated/python-api.json is not aligned to 0.6.0")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    print("documentation checks: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
