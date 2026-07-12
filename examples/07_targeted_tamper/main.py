from __future__ import annotations

import json
import sys
from pathlib import Path

import inkreceipts


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    receipt = inkreceipts.mock_receipt("quote")
    clean = receipt.write_json(out / "quote.json")
    tampered = out / "quote-tampered.json"
    data = json.loads(clean.read_text(encoding="utf-8"))
    data["outcome"]["premium"] = "12000.00"
    tampered.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"before={inkreceipts.verify(clean).status.value}")
    print(f"after={inkreceipts.verify(tampered).status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
