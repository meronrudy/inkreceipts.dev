from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..constants import DEFAULT_PROFILE, RECEIPT_KIND, RECEIPT_SCHEMA_ID
from .actor import Actor
from .ai_risk import DependencyContext, Exposure, Uncertainty
from .authority import Authority
from .consequence import Consequence
from .control import Control
from .enums import Action
from .evidence import Evidence
from .geospatial import GeospatialContext
from .integrity import IntegrityMetadata
from .outcome import Outcome
from .parent import ParentReceipt
from .report import VerificationReport
from .review import Review


def generate_receipt_id() -> str:
    return f"ir_{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}_{uuid4().hex[:10]}"


class InkReceipt(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    kind: str = RECEIPT_KIND
    schema_uri: str = Field(default=RECEIPT_SCHEMA_ID, alias="schema")
    schema_version: str = "0.1.0"
    profile: str = DEFAULT_PROFILE
    receipt_id: str = Field(default_factory=generate_receipt_id)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    action: Action | None = None
    actor: Actor | None = None
    authority: Authority | None = None
    evidence: list[Evidence] | None = None
    controls: list[Control] | None = None
    review: Review | None = None
    outcome: Outcome | None = None
    consequence: Consequence | None = None
    exposure: Exposure | None = None
    uncertainty: Uncertainty | None = None
    dependencies: DependencyContext | None = None
    geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None
    parents: list[ParentReceipt] = Field(default_factory=list)
    integrity: IntegrityMetadata = Field(default_factory=IntegrityMetadata)

    @field_validator("schema_uri")
    @classmethod
    def validate_schema(cls, value: str) -> str:
        if not value.startswith("https://inkreceipts.dev/schema/"):
            raise ValueError("schema must be in the https://inkreceipts.dev/schema namespace")
        return value

    @model_validator(mode="after")
    def validate_consistency(self) -> InkReceipt:
        if self.review is not None and self.review.required and self.review.status.value == "not_required":
            raise ValueError("review.status cannot be not_required when review.required is true")
        if self.outcome is not None and self.consequence is not None and self.outcome.currency != self.consequence.currency:
            raise ValueError("outcome.currency and consequence.currency must match")
        if (
            self.authority is not None
            and self.outcome is not None
            and self.authority.limit is not None
            and self.outcome.limit is not None
            and self.outcome.limit > self.authority.limit
        ):
            raise ValueError("outcome.limit exceeds authority.limit")
        return self

    def _exclude_none(self) -> bool:
        from ..core.receipt import is_builtin_profile

        return not is_builtin_profile(self.profile)

    def signable_payload(self) -> dict[str, Any]:
        data = self.model_dump(mode="json", by_alias=True, exclude_none=self._exclude_none())
        data.pop("integrity", None)
        return data

    def to_json(self) -> dict[str, Any]:
        return self.model_dump(mode="json", by_alias=True, exclude_none=self._exclude_none())

    def to_json_str(self, *, indent: int = 2) -> str:
        return self.model_dump_json(indent=indent, by_alias=True, exclude_none=self._exclude_none())

    def write_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_json_str() + "\n", encoding="utf-8")
        return target

    def as_parent(self) -> ParentReceipt:
        return ParentReceipt(receipt_id=self.receipt_id, sha256=self.integrity.payload_sha256)

    def disclose(self, include: list[str], signer: Any = None) -> InkReceipt:
        from ..disclosure import disclose

        return disclose(self, include=include, signer=signer)

    def matches_profile(self, profile_name: str) -> bool:
        from ..profiles import matches_profile

        return matches_profile(self, profile_name)

    @classmethod
    def issue(
        cls,
        *,
        action: Action | str,
        actor: Actor | dict[str, Any],
        authority: Authority | dict[str, Any],
        evidence: list[Evidence | dict[str, Any]],
        controls: list[Control | dict[str, Any]],
        review: Review | dict[str, Any],
        outcome: Outcome | dict[str, Any],
        consequence: Consequence | dict[str, Any],
        exposure: Exposure | dict[str, Any] | None = None,
        uncertainty: Uncertainty | dict[str, Any] | None = None,
        dependencies: DependencyContext | dict[str, Any] | None = None,
        geospatial: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None = None,
        signer: Any = None,
        profile: str = DEFAULT_PROFILE,
        parents: list[ParentReceipt | dict[str, Any]] | None = None,
        receipt_id: str | None = None,
        timestamp: datetime | None = None,
        schema_version: str = "0.1.0",
    ) -> InkReceipt:
        resolved_action = Action(action)
        resolved_profile = profile
        if resolved_profile == DEFAULT_PROFILE:
            from ..profiles import profile_for_action

            resolved_profile = profile_for_action(resolved_action)
        receipt = cls(
            action=resolved_action,
            actor=Actor.model_validate(actor),
            authority=Authority.model_validate(authority),
            evidence=[Evidence.model_validate(item) for item in evidence],
            controls=[Control.model_validate(item) for item in controls],
            review=Review.model_validate(review),
            outcome=Outcome.model_validate(outcome),
            consequence=Consequence.model_validate(consequence),
            exposure=Exposure.model_validate(exposure) if exposure is not None else None,
            uncertainty=Uncertainty.model_validate(uncertainty) if uncertainty is not None else None,
            dependencies=DependencyContext.model_validate(dependencies) if dependencies is not None else None,
            geospatial=geospatial,
            parents=[ParentReceipt.model_validate(item) for item in (parents or [])],
            profile=resolved_profile,
            receipt_id=receipt_id or generate_receipt_id(),
            timestamp=timestamp or datetime.now(UTC),
            schema_version=schema_version,
        )
        return receipt.sign(signer=signer)

    @classmethod
    def issue_profile(
        cls,
        *,
        profile: str,
        signer: Any = None,
        parents: list[ParentReceipt | dict[str, Any]] | None = None,
        receipt_id: str | None = None,
        timestamp: datetime | None = None,
        schema_version: str = "0.1.0",
        payload: dict[str, Any] | None = None,
    ) -> InkReceipt:
        receipt = cls(
            profile=profile,
            parents=[ParentReceipt.model_validate(item) for item in (parents or [])],
            receipt_id=receipt_id or generate_receipt_id(),
            timestamp=timestamp or datetime.now(UTC),
            schema_version=schema_version,
            **(payload or {}),
        )
        return receipt.sign(signer=signer)

    def sign(self, signer: Any = None) -> InkReceipt:
        from ..crypto.signer import resolve_signer

        resolved = resolve_signer(signer)
        return resolved.sign_receipt(self)

    def verify(self, *, mode: str = "strict") -> VerificationReport:
        from ..verification import verify_receipt

        return verify_receipt(self, mode=mode)
