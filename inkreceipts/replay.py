from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import InkReceipt
from .verification import load_receipt_artifact, receipt_from_dict


def _append_literal_argument(lines: list[str], name: str, value: Any) -> None:
    rendered = json.dumps(value, indent=4).splitlines()
    if not rendered:
        return
    lines.append(f"    {name}={rendered[0]}")
    for line in rendered[1:]:
        lines.append(f"    {line}")
    lines[-1] = f"{lines[-1]},"


def _load_receipt(target: Any) -> InkReceipt:
    if isinstance(target, InkReceipt):
        return target
    if isinstance(target, Path):
        return load_receipt_artifact(target)[0]
    if isinstance(target, str):
        path = Path(target)
        if path.exists():
            return load_receipt_artifact(path)[0]
        return receipt_from_dict(json.loads(target))
    if isinstance(target, bytes):
        return receipt_from_dict(json.loads(target.decode("utf-8")))
    raise TypeError("replay() expects a receipt path, JSON payload, bytes, or InkReceipt")


def replay(target: Any) -> str:
    receipt = _load_receipt(target)
    authority = receipt.authority.to_dict() if receipt.authority else None
    evidence = receipt.evidence.to_dict() if receipt.evidence else None
    controls = [control.to_dict() for control in receipt.controls] if receipt.controls else None
    review = receipt.review.to_dict() if receipt.review else None
    consequence = receipt.consequence.to_dict() if receipt.consequence else None

    python_lines = [
        "import bankabil",
        "",
        "receipt = bankabil.issue(",
        f"    domain={receipt.from_institution.value.lower()!r},",
        f"    command={receipt.command.value.lower()!r},",
        f"    event={receipt.human_readable!r},",
        f"    action={receipt.action!r},",
        f"    model_version={receipt.model_version!r},",
        f"    policy_version={receipt.policy_version!r},",
    ]

    if authority is not None:
        _append_literal_argument(python_lines, "authority", authority)
    if evidence is not None:
        _append_literal_argument(python_lines, "evidence", evidence)
    if controls is not None:
        _append_literal_argument(python_lines, "controls", controls)
    if review is not None:
        _append_literal_argument(python_lines, "review", review)
    if consequence is not None:
        _append_literal_argument(python_lines, "consequence", consequence)

    python_lines.extend(
        [
            ")",
            "",
            "paths = receipt.write_all('.', base_name='my-first-bankabil-receipt')",
            "print(paths['json'])",
            "print(paths['signature_json'])",
        ]
    )

    cli_parts = [
        "bankabil issue",
        receipt.from_institution.value.lower(),
        receipt.command.value.lower(),
        f"--event {json.dumps(receipt.human_readable)}",
        f"--action {json.dumps(receipt.action)}",
        f"--model-version {json.dumps(receipt.model_version)}",
        f"--policy-version {json.dumps(receipt.policy_version)}",
        "--out .",
    ]

    return "\n".join(
        [
            "Python API",
            "```python",
            "\n".join(python_lines),
            "```",
            "",
            "CLI skeleton",
            "```bash",
            " ".join(cli_parts),
            "```",
        ]
    )
