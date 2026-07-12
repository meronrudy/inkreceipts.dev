from __future__ import annotations

import sys
from pathlib import Path

import inkreceipts


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    receipt = inkreceipts.mock_receipt("quote")
    path = receipt.write_json(out / "quote.json")
    print(f"receipt={path}")
    print(f"status={receipt.verify().status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
