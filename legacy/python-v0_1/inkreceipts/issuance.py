from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

from .models import AuthorityBoundary, Consequence, ControlResult, EvidenceReference, HumanReview, InkReceipt
from .utils import _enum_from_string, _receipt_id
from .verification import infer_direction_from_command
from .vocabulary import (
    DEFAULT_ACTIONS,
    DEFAULT_INVARIANTS,
    DEFAULT_TITLES,
    EDGE_BY_DIRECTION,
    INSTITUTIONS_BY_DIRECTION,
    ArtifactProfile,
    Command,
)


def _coerce_authority(value: Any) -> Optional[AuthorityBoundary]:
    if value is None or value == "":
        return None
    if isinstance(value, AuthorityBoundary):
        return value
    if isinstance(value, Mapping):
        return AuthorityBoundary.from_dict(value)
    raise TypeError("authority must be an AuthorityBoundary or mapping")


def _coerce_evidence(value: Any) -> Optional[EvidenceReference]:
    if value is None or value == "":
        return None
    if isinstance(value, EvidenceReference):
        return value
    if isinstance(value, Mapping):
        return EvidenceReference.from_dict(value)
    raise TypeError("evidence must be an EvidenceReference or mapping")


def _coerce_controls(values: Optional[Sequence[Any]]) -> Sequence[ControlResult]:
    if not values:
        return ()

    controls = []
    for value in values:
        if isinstance(value, ControlResult):
            controls.append(value)
        elif isinstance(value, Mapping):
            controls.append(ControlResult.from_dict(value))
        else:
            raise TypeError("controls must contain ControlResult values or mappings")
    return tuple(controls)


def _coerce_review(value: Any) -> Optional[HumanReview]:
    if value is None or value == "":
        return None
    if isinstance(value, HumanReview):
        return value
    if isinstance(value, Mapping):
        return HumanReview.from_dict(value)
    raise TypeError("review must be a HumanReview or mapping")


def _coerce_consequence(value: Any) -> Optional[Consequence]:
    if value is None or value == "":
        return None
    if isinstance(value, Consequence):
        return value
    if isinstance(value, Mapping):
        return Consequence.from_dict(value)
    raise TypeError("consequence must be a Consequence or mapping")


def issue(
    domain: str,
    command: str,
    event: str,
    invariant: Optional[str] = None,
    receipt_id: Optional[str] = None,
    title: Optional[str] = None,
    action: Optional[str] = None,
    authority: Any = None,
    evidence: Any = None,
    controls: Optional[Sequence[Any]] = None,
    review: Any = None,
    consequence: Any = None,
    profile: str | ArtifactProfile = ArtifactProfile.BANKABIL_RECEIPT,
    evidence_hash: str = "",
    model_id: str = "",
    route_id: str = "",
    model_version: str = "",
    policy_version: str = "",
) -> InkReceipt:
    cmd = _enum_from_string(Command, command)
    direction = infer_direction_from_command(cmd)
    edge = EDGE_BY_DIRECTION[direction]
    from_inst, to_inst = INSTITUTIONS_BY_DIRECTION[direction]

    expected_domain = from_inst.value.lower()
    normalized_domain = str(domain).strip().lower()

    if normalized_domain not in {"banking", "insurance", "legal"}:
        raise ValueError("domain must be one of: banking, insurance, legal")

    if normalized_domain != expected_domain.lower():
        raise ValueError(
            f"Command {cmd.value} is spoken by {from_inst.value}, not {domain}. "
            f"Use domain={expected_domain!r}."
        )

    evidence_ref = _coerce_evidence(evidence)
    evidence_hash_value = evidence_hash or (evidence_ref.sha256 if evidence_ref else "")

    return InkReceipt(
        receipt_id=receipt_id or _receipt_id("Receipt"),
        title=title or DEFAULT_TITLES[cmd],
        from_institution=from_inst,
        to_institution=to_inst,
        edge=edge,
        direction=direction,
        command=cmd,
        action=action or DEFAULT_ACTIONS[cmd],
        invariant=invariant or DEFAULT_INVARIANTS[cmd],
        human_readable=event,
        authority=_coerce_authority(authority),
        evidence=evidence_ref,
        controls=tuple(_coerce_controls(controls)),
        review=_coerce_review(review),
        consequence=_coerce_consequence(consequence),
        profile=_enum_from_string(ArtifactProfile, profile),
        evidence_hash=evidence_hash_value,
        model_id=model_id,
        route_id=route_id,
        model_version=model_version or model_id,
        policy_version=policy_version,
    )


class Banking:
    """Banking speaks capital."""

    @staticmethod
    def allocate(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("banking", "allocate", event, invariant, **kwargs)

    @staticmethod
    def commit(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("banking", "commit", event, invariant, **kwargs)

    @staticmethod
    def settle(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("banking", "settle", event, invariant, **kwargs)

    @staticmethod
    def attest(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("banking", "attest", event, invariant, **kwargs)

    @staticmethod
    def transfer(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("banking", "transfer", event, invariant, **kwargs)

    @staticmethod
    def reconcile(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("banking", "reconcile", event, invariant, **kwargs)


class Insurance:
    """Insurance speaks risk."""

    @staticmethod
    def assess(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("insurance", "assess", event, invariant, **kwargs)

    @staticmethod
    def bind(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("insurance", "bind", event, invariant, **kwargs)

    @staticmethod
    def release(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("insurance", "release", event, invariant, **kwargs)

    @staticmethod
    def declare(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("insurance", "declare", event, invariant, **kwargs)

    @staticmethod
    def evidence(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("insurance", "evidence", event, invariant, **kwargs)

    @staticmethod
    def indemnify(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("insurance", "indemnify", event, invariant, **kwargs)


class Legal:
    """Legal speaks authority."""

    @staticmethod
    def authorize(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("legal", "authorize", event, invariant, **kwargs)

    @staticmethod
    def encumber(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("legal", "encumber", event, invariant, **kwargs)

    @staticmethod
    def discharge(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("legal", "discharge", event, invariant, **kwargs)

    @staticmethod
    def define(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("legal", "define", event, invariant, **kwargs)

    @staticmethod
    def constrain(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("legal", "constrain", event, invariant, **kwargs)

    @staticmethod
    def adjudicate(event: str, invariant: Optional[str] = None, **kwargs: Any) -> InkReceipt:
        return issue("legal", "adjudicate", event, invariant, **kwargs)
