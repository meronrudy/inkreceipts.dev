from __future__ import annotations

from collections.abc import Sequence

from .models import InkReceipt

REQUIRED_RECEIPT_FIELDS: tuple[str, ...] = (
    "action",
    "actor",
    "authority",
    "review",
    "outcome",
    "consequence",
)

REPLAY_REQUIRED_FIELDS: tuple[str, ...] = REQUIRED_RECEIPT_FIELDS + ("evidence", "controls")


def missing_receipt_fields(
    receipt: InkReceipt,
    *,
    fields: Sequence[str] = REQUIRED_RECEIPT_FIELDS,
) -> list[str]:
    return [field_name for field_name in fields if getattr(receipt, field_name) is None]


__all__ = ["REPLAY_REQUIRED_FIELDS", "REQUIRED_RECEIPT_FIELDS", "missing_receipt_fields"]
