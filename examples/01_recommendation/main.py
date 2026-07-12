from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

import inkreceipts


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    actor = inkreceipts.Actor(organization="example-mga", service="commercial-underwriter", model="contractor-risk-v3")
    authority = inkreceipts.Authority(
        principal="example-carrier",
        permitted_action="recommend_quote",
        profile="da-contractors-2026-04",
        limit=Decimal("1000000.00"),
    )
    evidence = [inkreceipts.Evidence(kind="submission", reference="submission://SUB-1048", sha256="a" * 64)]
    controls = [inkreceipts.Control(name="appetite_check", status=inkreceipts.ControlStatus.PASS)]
    review = inkreceipts.Review(required=False, status=inkreceipts.ReviewStatus.NOT_REQUIRED)
    receipt = inkreceipts.recommendation(
        submission_id="SUB-1048",
        recommendation="quote",
        actor=actor,
        authority=authority,
        evidence=evidence,
        controls=controls,
        review=review,
        premium=Decimal("18420.00"),
        limit=Decimal("1000000.00"),
    )
    path = receipt.write_json(out / "recommendation.json")
    print(f"receipt={path}")
    print(f"status={receipt.verify().status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
