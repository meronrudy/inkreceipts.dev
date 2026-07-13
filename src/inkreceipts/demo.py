from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from .geo import underwriting_geospatial
from .models import (
    Actor,
    Authority,
    Control,
    ControlStatus,
    Evidence,
    GeospatialPoint,
    InkReceipt,
    Review,
    ReviewStatus,
    VerificationReport,
)
from .render import render_receipt
from .verification import verify_receipt
from .workflows import quote, recommendation


@dataclass
class DemoResult:
    receipt: InkReceipt
    report: VerificationReport
    receipt_path: Path
    chain_path: Path | None
    next_step: str


def _demo_inputs() -> dict[str, Any]:
    return {
        "actor": Actor(organization="example-mga", service="commercial-underwriter", model="contractor-risk-v3"),
        "authority": Authority(
            principal="example-carrier",
            permitted_action="recommend_quote",
            profile="da-contractors-2026-04",
            limit=Decimal("1000000.00"),
        ),
        "evidence": [
            Evidence(kind="submission", reference="submission://SUB-1048", sha256="a" * 64, media_type="application/json"),
            Evidence(kind="loss_runs", reference="s3://private/loss-runs.pdf", sha256="b" * 64, media_type="application/pdf"),
        ],
        "controls": [
            Control(name="appetite_check", status=ControlStatus.PASS, detail="Submission is within appetite."),
            Control(name="authority_limit", status=ControlStatus.PASS, detail="Quoted limit is within delegated authority."),
        ],
        "review": Review(required=False, status=ReviewStatus.NOT_REQUIRED, summary="Straight-through quote within delegated authority."),
        "geospatial": underwriting_geospatial(
            insured_location=GeospatialPoint(latitude=51.5074, longitude=-0.1278, label="Insured location"),
            hazard_location=GeospatialPoint(latitude=51.5007, longitude=-0.1246, label="Flood hazard centroid"),
            authority_center=GeospatialPoint(latitude=51.5155, longitude=-0.0922, label="Authority office"),
            authority_radius_m=5000,
        ),
    }


def mock_receipt(action: str = "recommendation", signer: Any = None) -> InkReceipt:
    data = _demo_inputs()
    if action == "recommendation":
        return recommendation(
            submission_id="SUB-1048",
            recommendation="quote",
            actor=data["actor"],
            authority=data["authority"],
            evidence=data["evidence"],
            controls=data["controls"],
            review=data["review"],
            signer=signer,
            premium=Decimal("18420.00"),
            limit=Decimal("1000000.00"),
            geospatial=data["geospatial"],
        )
    if action == "quote":
        prior = mock_receipt("recommendation", signer=signer)
        return quote(
            actor=data["actor"],
            authority=data["authority"],
            evidence=data["evidence"],
            controls=data["controls"],
            review=data["review"],
            premium=Decimal("18420.00"),
            limit=Decimal("1000000.00"),
            signer=signer,
            parents=[prior],
            geospatial=data["geospatial"],
        )
    raise ValueError("mock_receipt supports recommendation and quote in v0.5")


def demo(profile: str = "underwriting", out_dir: str | Path = "receipts", signer: Any = None) -> DemoResult:
    if profile != "underwriting":
        raise ValueError("v0.5 demo supports the underwriting profile only")
    data = _demo_inputs()
    recommendation_receipt = mock_receipt("recommendation", signer=signer)
    receipt = quote(
        actor=data["actor"],
        authority=data["authority"],
        evidence=data["evidence"],
        controls=data["controls"],
        review=data["review"],
        premium=Decimal("18420.00"),
        limit=Decimal("1000000.00"),
        signer=signer,
        parents=[recommendation_receipt],
        geospatial=data["geospatial"],
    )
    report = verify_receipt(receipt)
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    receipt_path = target_dir / "underwriting-quote.json"
    chain_path = target_dir / "underwriting-chain.json"
    receipt.write_json(receipt_path)
    chain_path.write_text(
        json.dumps(
            [item.to_json() for item in [recommendation_receipt, receipt]],
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    return DemoResult(
        receipt=receipt,
        report=report,
        receipt_path=receipt_path,
        chain_path=chain_path,
        next_step=f"inkreceipts replay {receipt_path}",
    )


def render_demo(result: DemoResult) -> str:
    return render_receipt(result.receipt, result.report, path=result.receipt_path, next_step=result.next_step)
