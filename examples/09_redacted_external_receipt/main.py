from __future__ import annotations

import sys
from pathlib import Path

import inkreceipts


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    source = inkreceipts.mock_receipt("quote")
    public = source.disclose(
        include=[
            "action",
            "actor.organization",
            "authority",
            "controls",
            "review",
            "outcome",
            "consequence",
        ]
    )
    source.write_json(out / "source.json")
    public.write_json(out / "public.json")
    print(f"status={inkreceipts.verify(out / 'public.json').status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
