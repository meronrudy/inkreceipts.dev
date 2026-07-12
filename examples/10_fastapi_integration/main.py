from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI

import inkreceipts

app = FastAPI(title="Ink Receipts Example")


def issue_quote() -> inkreceipts.InkReceipt:
    return inkreceipts.mock_receipt("quote")


@app.post("/quote")
def quote_route() -> dict[str, str]:
    receipt = issue_quote()
    return {"receipt_id": receipt.receipt_id}


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    receipt = issue_quote()
    path = receipt.write_json(out / "fastapi-quote.json")
    print(f"app={app.title}")
    print(f"receipt={path}")
    print(f"status={receipt.verify().status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
