from __future__ import annotations

import sys
from pathlib import Path

import inkreceipts


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    parent = inkreceipts.mock_receipt("recommendation")
    receipt = inkreceipts.referral(
        trigger="project_value_above_authority_limit",
        destination="senior-underwriter",
        actor=parent.actor,
        authority=parent.authority,
        evidence=parent.evidence,
        controls=parent.controls,
        review=parent.review,
        parents=[parent],
    )
    path = receipt.write_json(out / "referral.json")
    print(f"receipt={path}")
    print(f"status={receipt.verify().status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
