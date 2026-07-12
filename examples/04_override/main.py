from __future__ import annotations

import sys
from pathlib import Path

import inkreceipts


def run(out_dir: str | Path = "artifacts") -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    recommendation = inkreceipts.mock_receipt("recommendation")
    referral = inkreceipts.referral(
        trigger="project_value_above_authority_limit",
        destination="senior-underwriter",
        actor=recommendation.actor,
        authority=recommendation.authority,
        evidence=recommendation.evidence,
        controls=recommendation.controls,
        review=recommendation.review,
        parents=[recommendation],
    )
    receipt = inkreceipts.override(
        prior_receipt=referral,
        reviewer="underwriter-218",
        reason_code="verified_mitigation",
        actor=referral.actor,
        authority=referral.authority,
        evidence=referral.evidence,
        controls=referral.controls,
    )
    path = receipt.write_json(out / "override.json")
    print(f"receipt={path}")
    print(f"status={receipt.verify().status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
