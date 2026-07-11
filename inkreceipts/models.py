from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Optional, Tuple

from .metadata import (
    ACTIVATION_EVENT,
    CANONICAL_LOOP_KIND,
    CANONICAL_RECEIPT_KIND,
    KERNEL_NAME,
    SDK_NAME,
    SIGNATURE_KIND,
    __version__,
)
from .signing import sign_payload
from .utils import _json_dumps, _now_ms, _sha256_hex, _slug, _stable_json_bytes, _rust_string
from .vocabulary import ArtifactProfile, Command, Direction, Edge, Institution, Severity


@dataclass(frozen=True)
class Finding:
    severity: Severity
    code: str
    message: str
    expected: Optional[str] = None
    received: Optional[str] = None
    fix: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity.value,
            "code": self.code,
            "message": self.message,
            "expected": self.expected,
            "received": self.received,
            "fix": self.fix,
        }


@dataclass(frozen=True)
class VerificationReport:
    lawful: bool
    holonomy_preserved: bool = False
    touches_banking: bool = False
    touches_insurance: bool = False
    touches_legal: bool = False
    starts_and_ends_in_capital: bool = False
    digest: str = ""
    findings: Tuple[Finding, ...] = field(default_factory=tuple)
    verification_mode: str = "unsigned"
    integrity_verified: bool = False
    signature_verified: bool = False
    legacy_unsigned: bool = False
    signer_key_id: str = ""
    receipt_kind: str = ""

    @property
    def passed(self) -> bool:
        return not any(finding.severity == Severity.FAIL for finding in self.findings)

    @property
    def status(self) -> str:
        if any(finding.severity == Severity.FAIL for finding in self.findings):
            return "FAIL"
        if any(finding.severity == Severity.WARNING for finding in self.findings):
            return "WARNING"
        return "PASS"

    @property
    def integrity_status(self) -> str:
        if self.legacy_unsigned:
            return "legacy/unsigned"
        if self.signature_verified and self.integrity_verified:
            return "authentic and unaltered"
        if self.status == "FAIL":
            return "tampered or unverifiable"
        return "unverified"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "lawful": self.lawful,
            "holonomy_preserved": self.holonomy_preserved,
            "touches_banking": self.touches_banking,
            "touches_insurance": self.touches_insurance,
            "touches_legal": self.touches_legal,
            "starts_and_ends_in_capital": self.starts_and_ends_in_capital,
            "digest": self.digest,
            "verification_mode": self.verification_mode,
            "integrity_verified": self.integrity_verified,
            "signature_verified": self.signature_verified,
            "legacy_unsigned": self.legacy_unsigned,
            "signer_key_id": self.signer_key_id,
            "receipt_kind": self.receipt_kind,
            "integrity_status": self.integrity_status,
            "findings": [finding.to_dict() for finding in self.findings],
        }

    def print(self) -> None:
        from .render import render_report

        print(render_report(self))


@dataclass(frozen=True)
class AuthorityBoundary:
    actor: str
    principal: str
    boundary: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AuthorityBoundary":
        return cls(
            actor=str(data.get("actor", "")),
            principal=str(data.get("principal", "")),
            boundary=str(data.get("boundary", "")),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "actor": self.actor,
            "principal": self.principal,
            "boundary": self.boundary,
        }


@dataclass(frozen=True)
class EvidenceReference:
    kind: str
    reference: str
    sha256: str = ""
    summary: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EvidenceReference":
        return cls(
            kind=str(data.get("kind", "")),
            reference=str(data.get("reference", "")),
            sha256=str(data.get("sha256", data.get("hash", ""))),
            summary=str(data.get("summary", "")),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "kind": self.kind,
            "reference": self.reference,
            "sha256": self.sha256,
            "summary": self.summary,
        }


@dataclass(frozen=True)
class ControlResult:
    name: str
    result: str
    detail: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ControlResult":
        return cls(
            name=str(data.get("name", "")),
            result=str(data.get("result", "")),
            detail=str(data.get("detail", "")),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "name": self.name,
            "result": self.result,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class HumanReview:
    status: str
    reviewer: str = ""
    summary: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HumanReview":
        return cls(
            status=str(data.get("status", "")),
            reviewer=str(data.get("reviewer", "")),
            summary=str(data.get("summary", "")),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "status": self.status,
            "reviewer": self.reviewer,
            "summary": self.summary,
        }


@dataclass(frozen=True)
class Consequence:
    summary: str
    amount: Optional[float] = None
    currency: str = "USD"

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Consequence":
        amount_value = data.get("amount")
        amount = None if amount_value in (None, "") else float(amount_value)
        return cls(
            summary=str(data.get("summary", "")),
            amount=amount,
            currency=str(data.get("currency", "USD")),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "summary": self.summary,
            "amount": self.amount,
            "currency": self.currency,
        }


@dataclass(frozen=True)
class ReceiptSignature:
    algorithm: str
    key_id: str
    public_key: str
    receipt_sha256: str
    signed_at: str
    signature: str
    kind: str = SIGNATURE_KIND

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ReceiptSignature":
        return cls(
            algorithm=str(data.get("algorithm", "")),
            key_id=str(data.get("key_id", "")),
            public_key=str(data.get("public_key", "")),
            receipt_sha256=str(data.get("receipt_sha256", "")),
            signed_at=str(data.get("signed_at", "")),
            signature=str(data.get("signature", "")),
            kind=str(data.get("kind", SIGNATURE_KIND)),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "kind": self.kind,
            "algorithm": self.algorithm,
            "key_id": self.key_id,
            "public_key": self.public_key,
            "receipt_sha256": self.receipt_sha256,
            "signed_at": self.signed_at,
            "signature": self.signature,
        }

    def to_json_str(self) -> str:
        return _json_dumps(self.to_dict())

    def write_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_json_str() + "\n", encoding="utf-8")
        return target


@dataclass(frozen=True)
class InkReceipt:
    receipt_id: str
    title: str
    from_institution: Institution
    to_institution: Institution
    edge: Edge
    direction: Direction
    command: Command
    invariant: str
    human_readable: str
    action: str = ""
    authority: Optional[AuthorityBoundary] = None
    evidence: Optional[EvidenceReference] = None
    controls: Tuple[ControlResult, ...] = field(default_factory=tuple)
    review: Optional[HumanReview] = None
    consequence: Optional[Consequence] = None
    profile: ArtifactProfile = ArtifactProfile.BANKABIL_RECEIPT
    timestamp_ms: int = field(default_factory=_now_ms)
    evidence_hash: str = ""
    model_id: str = ""
    route_id: str = ""
    model_version: str = ""
    policy_version: str = ""
    kind: str = CANONICAL_RECEIPT_KIND
    sdk: str = SDK_NAME
    sdk_version: str = __version__
    kernel: str = KERNEL_NAME
    body_digest: str = ""

    def verify(self, signature: Optional[ReceiptSignature] = None) -> VerificationReport:
        from .verification import verify_receipt

        return verify_receipt(self, signature=signature)

    def payload(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "kind": self.kind,
            "sdk": self.sdk,
            "sdk_version": self.sdk_version,
            "kernel": self.kernel,
            "profile": self.profile.value,
            "receipt_id": self.receipt_id,
            "title": self.title,
            "from": self.from_institution.value,
            "to": self.to_institution.value,
            "edge": self.edge.value,
            "direction": self.direction.value,
            "command": self.command.value,
            "action": self.action,
            "invariant": self.invariant,
            "human_readable": self.human_readable,
            "timestamp_ms": self.timestamp_ms,
            "evidence_hash": self.evidence_hash,
            "model_id": self.model_id,
            "route_id": self.route_id,
            "model_version": self.model_version,
            "policy_version": self.policy_version,
        }

        if self.authority is not None:
            data["authority"] = self.authority.to_dict()
        if self.evidence is not None:
            data["evidence"] = self.evidence.to_dict()
        if self.controls:
            data["controls"] = [control.to_dict() for control in self.controls]
        if self.review is not None:
            data["review"] = self.review.to_dict()
        if self.consequence is not None:
            data["consequence"] = self.consequence.to_dict()

        return data

    def signature_bytes(self) -> bytes:
        return _stable_json_bytes(self.payload())

    def digest(self) -> str:
        return _sha256_hex(self.signature_bytes())

    def sign(self, key_path: str | Path | None = None) -> ReceiptSignature:
        return ReceiptSignature.from_dict(sign_payload(self.signature_bytes(), key_path=key_path))

    def to_json(self) -> Dict[str, Any]:
        data = self.payload()
        data["digest"] = self.digest()
        return data

    def to_json_str(self) -> str:
        return _json_dumps(self.to_json())

    def to_markdown(self) -> str:
        from .render import explain

        report = self.verify()
        controls = "\n".join(
            f"- **{control.result}** {control.name}: {control.detail}" for control in self.controls
        ) or "- none"
        authority = self.authority.to_dict() if self.authority else {"boundary": "none"}
        evidence = self.evidence.to_dict() if self.evidence else {"reference": "none"}
        review = self.review.to_dict() if self.review else {"status": "none"}
        consequence = self.consequence.to_dict() if self.consequence else {"summary": "none"}
        return f"""# {self.receipt_id}

## Action

- Title: `{self.title}`
- Action: `{self.action or self.command.value}`
- Event: {self.human_readable}

## Institutional Geometry

- Command: `{self.command.value}`
- From: `{self.from_institution.value}`
- To: `{self.to_institution.value}`
- Edge: `{self.edge.value}`
- Direction: `{self.direction.value}`
- Invariant: {self.invariant}

## Authority

- Actor: `{authority.get("actor", "")}`
- Principal: `{authority.get("principal", "")}`
- Boundary: {authority.get("boundary", "none")}

## Evidence

- Kind: `{evidence.get("kind", "")}`
- Reference: `{evidence.get("reference", "none")}`
- SHA-256: `{evidence.get("sha256", self.evidence_hash or "none")}`
- Summary: {evidence.get("summary", "")}

## Controls

{controls}

## Review

- Status: `{review.get("status", "none")}`
- Reviewer: `{review.get("reviewer", "")}`
- Summary: {review.get("summary", "")}

## Consequence

- Summary: {consequence.get("summary", "none")}
- Amount: `{consequence.get("amount", "none")}`
- Currency: `{consequence.get("currency", "USD")}`

## Versions

- Model version: `{self.model_version or self.model_id or "none"}`
- Policy version: `{self.policy_version or "none"}`
- Route ID: `{self.route_id or "none"}`
- Timestamp ms: `{self.timestamp_ms}`

## Verification

- Status: `{report.status}`
- Integrity: `{report.integrity_status}`
- Digest: `{report.digest}`

## Explanation

{explain(report)}
"""

    def to_rust(self) -> str:
        rust_struct = _slug(self.receipt_id).title().replace("_", "")
        authority_boundary = self.authority.boundary if self.authority else ""
        evidence_reference = self.evidence.reference if self.evidence else self.evidence_hash
        consequence_summary = self.consequence.summary if self.consequence else ""
        return f"""pub struct {rust_struct};

impl {rust_struct} {{
    pub const TITLE: &'static str = "{_rust_string(self.title)}";
    pub const ACTION: &'static str = "{_rust_string(self.action or self.command.value)}";
    pub const EVENT: &'static str = "{_rust_string(self.human_readable)}";
    pub const COMMAND: &'static str = "{_rust_string(self.command.value)}";
    pub const FROM: &'static str = "{_rust_string(self.from_institution.value)}";
    pub const TO: &'static str = "{_rust_string(self.to_institution.value)}";
    pub const AUTHORITY_BOUNDARY: &'static str = "{_rust_string(authority_boundary)}";
    pub const EVIDENCE_REFERENCE: &'static str = "{_rust_string(evidence_reference)}";
    pub const CONSEQUENCE: &'static str = "{_rust_string(consequence_summary)}";
}}
"""

    def write_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_json_str() + "\n", encoding="utf-8")
        return target

    def write_signature(
        self,
        path: str | Path,
        key_path: str | Path | None = None,
        signature: Optional[ReceiptSignature] = None,
    ) -> Path:
        sidecar = signature or self.sign(key_path=key_path)
        return sidecar.write_json(path)

    def write_markdown(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_markdown(), encoding="utf-8")
        return target

    def write_rust(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_rust(), encoding="utf-8")
        return target

    def write_all(
        self,
        directory: str | Path,
        base_name: Optional[str] = None,
        key_path: str | Path | None = None,
        signature: Optional[ReceiptSignature] = None,
    ) -> Dict[str, Path]:
        target_dir = Path(directory)
        target_dir.mkdir(parents=True, exist_ok=True)
        base = base_name or _slug(self.receipt_id)
        json_path = self.write_json(target_dir / f"{base}.json")
        signature_path = self.write_signature(
            target_dir / f"{base}.sig.json",
            key_path=key_path,
            signature=signature,
        )
        return {
            "json": json_path,
            "signature_json": signature_path,
            "markdown": self.write_markdown(target_dir / f"{base}.md"),
            "rust": self.write_rust(target_dir / f"{base}.rs"),
        }


@dataclass(frozen=True)
class HolonomyLoop:
    receipts: Tuple[InkReceipt, ...]

    def __init__(self, receipts: Iterable[InkReceipt]):
        object.__setattr__(self, "receipts", tuple(receipts))

    def verify(self) -> VerificationReport:
        from .verification import verify_loop

        return verify_loop(self)

    def to_json(self) -> Dict[str, Any]:
        report = self.verify()
        return {
            "kind": CANONICAL_LOOP_KIND,
            "sdk": SDK_NAME,
            "sdk_version": __version__,
            "kernel": KERNEL_NAME,
            "receipts": [receipt.to_json() for receipt in self.receipts],
            "verification": report.to_dict(),
        }

    def to_json_str(self) -> str:
        return _json_dumps(self.to_json())

    def to_markdown(self) -> str:
        from .render import explain

        report = self.verify()
        body = [
            "# Bankabil Supporting Loop",
            "",
            f"- Status: `{report.status}`",
            f"- Holonomy preserved: `{report.holonomy_preserved}`",
            f"- Touches Banking: `{report.touches_banking}`",
            f"- Touches Insurance: `{report.touches_insurance}`",
            f"- Touches Legal: `{report.touches_legal}`",
            f"- Digest: `{report.digest}`",
            "",
            "## Explanation",
            "",
            explain(report),
            "",
            "## Receipts",
            "",
        ]
        for index, receipt in enumerate(self.receipts, start=1):
            body.extend(
                [
                    f"### {index}. {receipt.title}",
                    "",
                    f"- Action: `{receipt.action or receipt.command.value}`",
                    f"- Event: {receipt.human_readable}",
                    f"- Movement: `{receipt.from_institution.value} -> {receipt.to_institution.value}`",
                    "",
                ]
            )
        return "\n".join(body)

    def write_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_json_str() + "\n", encoding="utf-8")
        return target

    def write_markdown(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_markdown(), encoding="utf-8")
        return target

    def write_all(self, directory: str | Path, base_name: str = "bankabil-loop") -> Dict[str, Path]:
        target_dir = Path(directory)
        target_dir.mkdir(parents=True, exist_ok=True)
        return {
            "json": self.write_json(target_dir / f"{base_name}.json"),
            "markdown": self.write_markdown(target_dir / f"{base_name}.md"),
        }


@dataclass(frozen=True)
class DemoResult:
    receipt: InkReceipt
    signature: ReceiptSignature
    loop: HolonomyLoop
    report: VerificationReport
    next_step: str
    activation_event: str = ACTIVATION_EVENT

    def write_all(self, directory: str | Path = ".") -> Dict[str, Path]:
        target_dir = Path(directory)
        target_dir.mkdir(parents=True, exist_ok=True)
        receipt_path = self.receipt.write_json(target_dir / "demo-receipt.json")
        signature_path = self.signature.write_json(target_dir / "demo-receipt.sig.json")
        loop_path = self.loop.write_json(target_dir / "demo-loop.json")
        return {
            "receipt_json": receipt_path,
            "signature_json": signature_path,
            "loop_json": loop_path,
        }
