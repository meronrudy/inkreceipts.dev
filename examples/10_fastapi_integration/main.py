from __future__ import annotations

import sys
from pathlib import Path

import inkreceipts

INSTALL_INSTRUCTION = 'FastAPI is not installed. Run `pip install -e ".[fastapi]"` and try again.'

try:
    from fastapi import FastAPI
except ModuleNotFoundError:  # pragma: no cover - exercised in CI without the extra
    FastAPI = None


app = FastAPI(title="Ink Receipts Example") if FastAPI is not None else None


def issue_quote() -> inkreceipts.InkReceipt:
    return inkreceipts.mock_receipt("quote")


if app is not None:

    @app.post("/quote")
    def quote_route() -> dict[str, str]:
        receipt = issue_quote()
        return {"receipt_id": receipt.receipt_id}


def run(out_dir: str | Path = "artifacts") -> int:
    if app is None:
        print(INSTALL_INSTRUCTION, file=sys.stderr)
        return 1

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
