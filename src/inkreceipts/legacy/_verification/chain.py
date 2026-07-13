from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from ..models import ChainLink, ChainVerificationReport, Finding, FindingSeverity, InkReceipt
from ..profiles import PROFILE_NAMES
from ..utils import path_exists
from .single import verify_receipt

ALLOWED_PARENT_ACTIONS: dict[str, set[str]] = {
    "recommendation": set(),
    "referral": {"recommendation"},
    "decline": {"recommendation"},
    "override": {"referral"},
    "quote": {"recommendation", "override"},
    "bind": {"quote"},
    "payment_recommendation": set(),
    "payment": {"payment_recommendation"},
    "dispute": {"payment"},
}


def _coerce_receipt(value: Any) -> InkReceipt:
    if isinstance(value, InkReceipt):
        return value
    if isinstance(value, dict):
        return InkReceipt.model_validate(value)
    if isinstance(value, bytes):
        return InkReceipt.model_validate_json(value.decode("utf-8"))
    if isinstance(value, (str, Path)):
        path = Path(value)
        if path_exists(path):
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                raise TypeError("chain list files must be loaded through verify_chain_path")
            return InkReceipt.model_validate(data)
        try:
            return InkReceipt.model_validate_json(str(value))
        except ValidationError as exc:
            raise ValueError("Chain target must be an existing path, directory, JSON list file, or inline receipt JSON.") from exc
    raise TypeError(f"Unsupported chain receipt: {type(value).__name__}")


def _load_chain_items(target: Any) -> list[InkReceipt]:
    if isinstance(target, list):
        return [_coerce_receipt(item) for item in target]
    if isinstance(target, (str, Path)):
        path = Path(target)
        if path.is_dir():
            return [
                InkReceipt.model_validate(json.loads(file_path.read_text(encoding="utf-8")))
                for file_path in sorted(path.glob("*.json"))
                if not file_path.name.endswith(".sig.json")
            ]
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [InkReceipt.model_validate(item) for item in data]
            return [InkReceipt.model_validate(data)]
    return [_coerce_receipt(target)]


def verify_chain(target: Any) -> ChainVerificationReport:
    receipts = _load_chain_items(target)
    report = ChainVerificationReport(
        receipt_reports=[verify_receipt(receipt) for receipt in receipts],
        links=[
            ChainLink(
                receipt_id=receipt.receipt_id,
                action=receipt.action.value if receipt.action is not None else "unknown",
                profile=receipt.profile,
                parent_receipt_ids=[parent.receipt_id for parent in receipt.parents],
                signer_key_id=receipt.integrity.signature.key_id if receipt.integrity.signature else None,
                signer_organization_id=receipt.integrity.signature.organization_id if receipt.integrity.signature else None,
            )
            for receipt in receipts
        ],
        verified_order=[receipt.receipt_id for receipt in receipts],
    )
    receipt_map = {receipt.receipt_id: receipt for receipt in receipts}
    order_map = {receipt.receipt_id: index for index, receipt in enumerate(receipts)}

    for receipt in receipts:
        if receipt.profile not in PROFILE_NAMES:
            report.findings.append(
                Finding(
                    severity=FindingSeverity.FAIL,
                    code="IR-CHAIN-007",
                    message="Receipt profile is unsupported for chain verification.",
                    path=f"{receipt.receipt_id}.profile",
                    observed=receipt.profile,
                )
            )

        for parent in receipt.parents:
            parent_receipt = receipt_map.get(parent.receipt_id)
            if parent_receipt is None:
                report.findings.append(
                    Finding(
                        severity=FindingSeverity.FAIL,
                        code="IR-CHAIN-001",
                        message="Referenced parent receipt is missing from the verified chain.",
                        path=f"{receipt.receipt_id}.parents",
                        expected=parent.receipt_id,
                    )
                )
                continue

            if parent.sha256 != parent_receipt.integrity.payload_sha256:
                report.findings.append(
                    Finding(
                        severity=FindingSeverity.FAIL,
                        code="IR-CHAIN-002",
                        message="Parent digest does not match the referenced artifact.",
                        path=f"{receipt.receipt_id}.parents",
                        expected=parent.sha256,
                        observed=parent_receipt.integrity.payload_sha256,
                    )
                )

            if order_map[parent_receipt.receipt_id] > order_map[receipt.receipt_id]:
                report.findings.append(
                    Finding(
                        severity=FindingSeverity.FAIL,
                        code="IR-CHAIN-004",
                        message="Parent appears after the child in the provided chain order.",
                        path=receipt.receipt_id,
                        expected=parent_receipt.receipt_id,
                        observed=receipt.receipt_id,
                    )
                )

            if receipt.action is not None and parent_receipt.action is not None:
                allowed_actions = ALLOWED_PARENT_ACTIONS.get(receipt.action.value, set())
            else:
                allowed_actions = set()
            if allowed_actions and (parent_receipt.action is None or parent_receipt.action.value not in allowed_actions):
                report.findings.append(
                    Finding(
                        severity=FindingSeverity.FAIL,
                        code="IR-CHAIN-003",
                        message="Parent action does not satisfy the expected sequence for this receipt type.",
                        path=receipt.receipt_id,
                        expected=sorted(allowed_actions),
                        observed=parent_receipt.action.value if parent_receipt.action is not None else None,
                    )
                )

            child_signature = receipt.integrity.signature
            parent_signature = parent_receipt.integrity.signature
            if (
                child_signature is not None
                and parent_signature is not None
                and child_signature.organization_id
                and parent_signature.organization_id
                and child_signature.organization_id != parent_signature.organization_id
            ):
                report.findings.append(
                    Finding(
                        severity=FindingSeverity.FAIL,
                        code="IR-CHAIN-005",
                        message="Signer organization changes across the receipt chain.",
                        path=receipt.receipt_id,
                        expected=parent_signature.organization_id,
                        observed=child_signature.organization_id,
                    )
                )

            if (
                receipt.authority is not None
                and parent_receipt.authority is not None
                and (
                    receipt.authority.principal != parent_receipt.authority.principal
                    or receipt.authority.profile != parent_receipt.authority.profile
                )
            ):
                report.findings.append(
                    Finding(
                        severity=FindingSeverity.FAIL,
                        code="IR-CHAIN-006",
                        message="Authority continuity is broken across the receipt chain.",
                        path=receipt.receipt_id,
                        expected={
                            "principal": parent_receipt.authority.principal,
                            "profile": parent_receipt.authority.profile,
                        },
                        observed={
                            "principal": receipt.authority.principal,
                            "profile": receipt.authority.profile,
                        },
                    )
                )

    return report


def verify_chain_path(path: str | Path) -> ChainVerificationReport:
    return verify_chain(Path(path))
