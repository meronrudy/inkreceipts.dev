from __future__ import annotations

from pathlib import Path
from typing import Any

from .demo import demo, mock_receipt
from .doctor import doctor
from .geo import (
    build_geospatial,
    geodesic_direct,
    geodesic_inverse,
    geodesic_path_length,
    geodesic_radius_check,
    underwriting_geospatial,
)
from .models import InkReceipt
from .render import explain
from .replay import replay
from .verification import (
    validate,
    verify,
    verify_batch,
    verify_bytes,
    verify_chain,
    verify_chain_path,
    verify_path,
    verify_receipt,
    verify_string,
)


def issue(**kwargs: Any) -> InkReceipt:
    return InkReceipt.issue(**kwargs)


def diff(old: InkReceipt | str | Path, new: InkReceipt | str | Path) -> list[tuple[str, Any, Any]]:
    from .utils import compare_values

    old_receipt = old if isinstance(old, InkReceipt) else InkReceipt.model_validate_json(Path(old).read_text(encoding="utf-8"))
    new_receipt = new if isinstance(new, InkReceipt) else InkReceipt.model_validate_json(Path(new).read_text(encoding="utf-8"))
    return compare_values(old_receipt.signable_payload(), new_receipt.signable_payload())


__all__ = [
    "demo",
    "diff",
    "doctor",
    "build_geospatial",
    "explain",
    "geodesic_direct",
    "geodesic_inverse",
    "geodesic_path_length",
    "geodesic_radius_check",
    "issue",
    "mock_receipt",
    "replay",
    "underwriting_geospatial",
    "validate",
    "verify",
    "verify_batch",
    "verify_bytes",
    "verify_chain",
    "verify_chain_path",
    "verify_path",
    "verify_receipt",
    "verify_string",
]
