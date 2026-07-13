from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from ._receipt_requirements import REPLAY_REQUIRED_FIELDS, missing_receipt_fields
from .geo import geospatial_to_json
from .models import InkReceipt, ReplayResult
from .utils import path_exists


def _load_receipt(target: Any) -> InkReceipt:
    if isinstance(target, InkReceipt):
        return target
    if isinstance(target, bytes):
        return InkReceipt.model_validate_json(target.decode("utf-8"))
    if isinstance(target, Path):
        return InkReceipt.model_validate_json(target.read_text(encoding="utf-8"))
    if isinstance(target, str):
        path = Path(target)
        if path_exists(path):
            return InkReceipt.model_validate_json(path.read_text(encoding="utf-8"))
        try:
            return InkReceipt.model_validate_json(target)
        except ValidationError as exc:
            raise ValueError("Replay target must be an existing path or valid inline receipt JSON.") from exc
    raise TypeError("Unsupported replay target")


def replay(target: Any) -> ReplayResult:
    receipt = _load_receipt(target)
    missing_fields = missing_receipt_fields(receipt, fields=REPLAY_REQUIRED_FIELDS)
    if missing_fields:
        raise ValueError(f"Receipt is missing required replay sections: {', '.join(sorted(missing_fields))}")

    assert receipt.action is not None
    assert receipt.actor is not None
    assert receipt.authority is not None
    assert receipt.evidence is not None
    assert receipt.controls is not None
    assert receipt.review is not None
    assert receipt.outcome is not None
    assert receipt.consequence is not None

    actor = receipt.actor.model_dump(mode="json")
    authority = receipt.authority.model_dump(mode="json")
    evidence = [item.model_dump(mode="json") for item in receipt.evidence]
    controls = [item.model_dump(mode="json") for item in receipt.controls]
    review = receipt.review.model_dump(mode="json")
    outcome = receipt.outcome.model_dump(mode="json")
    consequence = receipt.consequence.model_dump(mode="json")
    geospatial = geospatial_to_json(receipt.geospatial)
    parents = [item.model_dump(mode="json") for item in receipt.parents]
    python_lines = [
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
    ]
    if geospatial is not None:
        python_lines.append(f"    geospatial={geospatial!r},")
    python_lines.extend(
        [
            f"    parents={parents!r},",
            ")",
            "receipt.write_json('receipt.json')",
            "print(receipt.receipt_id)",
        ]
    )
    python_snippet = "\n".join(python_lines)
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
    if geospatial is not None:
        cli_snippet += f" --geospatial-json {json.dumps(json.dumps(geospatial))}"
    return ReplayResult(
        action=receipt.action.value,
        actor=receipt.actor,
        authority=receipt.authority,
        evidence=receipt.evidence,
        controls=receipt.controls,
        review=receipt.review,
        outcome=receipt.outcome,
        consequence=receipt.consequence,
        geospatial=receipt.geospatial,
        python_snippet=python_snippet,
        cli_snippet=cli_snippet,
    )
