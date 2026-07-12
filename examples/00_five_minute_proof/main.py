from __future__ import annotations

import json
import sys
from pathlib import Path

import inkreceipts


def run(out_dir: str | Path = "artifacts") -> int:
    target = Path(out_dir)
    result = inkreceipts.demo("underwriting", out_dir=target)
    tampered_path = target / "underwriting-quote-tampered.json"
    data = json.loads(result.receipt_path.read_text(encoding="utf-8"))
    data["outcome"]["premium"] = "12000.00"
    tampered_path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    before = inkreceipts.verify(result.receipt_path)
    after = inkreceipts.verify(tampered_path)
    print(f"demo_receipt={result.receipt_path}")
    print(f"verify_before={before.status.value}")
    print(f"verify_after={after.status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
