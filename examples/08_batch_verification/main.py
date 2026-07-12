from __future__ import annotations

import sys
from pathlib import Path

import inkreceipts


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    inkreceipts.mock_receipt("recommendation").write_json(out / "recommendation.json")
    inkreceipts.mock_receipt("quote").write_json(out / "quote.json")
    for path, report in inkreceipts.verify_batch(out):
        print(f"{path.name}={report.status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
