from __future__ import annotations

import json
import sys
from decimal import Decimal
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
    override = inkreceipts.override(
        prior_receipt=referral,
        reviewer="underwriter-218",
        reason_code="verified_mitigation",
        actor=referral.actor,
        authority=referral.authority,
        evidence=referral.evidence,
        controls=referral.controls,
    )
    quote = inkreceipts.quote(
        actor=override.actor,
        authority=override.authority,
        evidence=override.evidence,
        controls=override.controls,
        review=inkreceipts.Review(required=False, status=inkreceipts.ReviewStatus.NOT_REQUIRED),
        premium=Decimal("18420.00"),
        limit=Decimal("1000000.00"),
        parents=[override],
    )
    bind = inkreceipts.bind(
        quote_receipt=quote,
        binding_authority="BA-2026-04",
        subjectivities=["signed_application"],
        actor=quote.actor,
        authority=quote.authority,
        evidence=quote.evidence,
        controls=quote.controls,
        review=quote.review,
    )
    for name, receipt in {
        "recommendation.json": recommendation,
        "referral.json": referral,
        "override.json": override,
        "quote.json": quote,
        "bind.json": bind,
    }.items():
        receipt.write_json(out / name)
    (out / "chain.json").write_text(
        json.dumps(
            [receipt.to_json() for receipt in [recommendation, referral, override, quote, bind]],
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"bind_status={bind.verify().status.value}")
    print(f"chain_status={inkreceipts.verify_chain(out / 'chain.json').status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1] if len(sys.argv) > 1 else "artifacts"))
