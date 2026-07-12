from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import InkReceipt, ReplayResult


def _load_receipt(target: Any) -> InkReceipt:
    if isinstance(target, InkReceipt):
        return target
    if isinstance(target, (str, Path)):
        return InkReceipt.model_validate_json(Path(target).read_text(encoding="utf-8"))
    if isinstance(target, bytes):
        return InkReceipt.model_validate_json(target.decode("utf-8"))
    raise TypeError("Unsupported replay target")


def replay(target: Any) -> ReplayResult:
    receipt = _load_receipt(target)
    actor = receipt.actor.model_dump(mode="json")
    authority = receipt.authority.model_dump(mode="json")
    evidence = [item.model_dump(mode="json") for item in receipt.evidence]
    controls = [item.model_dump(mode="json") for item in receipt.controls]
    review = receipt.review.model_dump(mode="json")
    outcome = receipt.outcome.model_dump(mode="json")
    consequence = receipt.consequence.model_dump(mode="json")
    parents = [item.model_dump(mode="json") for item in receipt.parents]
    python_snippet = "\n".join(
        [
            "import inkreceipts",
            "",
            "receipt = inkreceipts.issue(",
            f"    action={receipt.action.value!r},",
            f"    actor={actor!r},",
            f"    authority={authority!r},",
            f"    evidence={evidence!r},",
            f"    controls={controls!r},",
            f"    review={review!r},",
            f"    outcome={outcome!r},",
            f"    consequence={consequence!r},",
            f"    parents={parents!r},",
            ")",
            "receipt.write_json('receipt.json')",
            "print(receipt.receipt_id)",
        ]
    )
    cli_snippet = (
        f"inkreceipts issue --action {receipt.action.value} "
        f"--actor-json {json.dumps(json.dumps(actor))} "
        f"--authority-json {json.dumps(json.dumps(authority))} "
        f"--evidence-json {json.dumps(json.dumps(evidence))} "
        f"--controls-json {json.dumps(json.dumps(controls))} "
        f"--review-json {json.dumps(json.dumps(review))} "
        f"--outcome-json {json.dumps(json.dumps(outcome))} "
        f"--consequence-json {json.dumps(json.dumps(consequence))}"
    )
    return ReplayResult(
        action=receipt.action.value,
        actor=receipt.actor,
        authority=receipt.authority,
        evidence=receipt.evidence,
        controls=receipt.controls,
        review=receipt.review,
        outcome=receipt.outcome,
        consequence=receipt.consequence,
        python_snippet=python_snippet,
        cli_snippet=cli_snippet,
    )
