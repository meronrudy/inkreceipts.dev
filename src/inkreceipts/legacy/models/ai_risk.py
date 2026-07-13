from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class Exposure(BaseModel):
    model_config = ConfigDict(extra="forbid")

    affected_asset: str = Field(min_length=1)
    affected_party: str = Field(min_length=1)
    economic_value: Decimal | None = None
    reversibility: str | None = None
    potential_severity_band: str | None = None
    jurisdiction: str | None = None
    currency: str = Field(default="USD", min_length=3, max_length=3)

    @field_serializer("economic_value", when_used="json")
    def serialize_economic_value(self, value: Decimal | None) -> str | None:
        return None if value is None else f"{value:.2f}"


class Uncertainty(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confidence: float | None = None
    missing_evidence: list[str] = Field(default_factory=list)
    model_disagreement: str | None = None
    out_of_distribution: bool = False
    unresolved_ambiguity: str | None = None


class DependencyContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_provider: str | None = None
    cloud_provider: str | None = None
    region: str | None = None
    identity_provider: str | None = None
    retrieval_corpus: str | None = None
    policy_engine: str | None = None
    external_tools: list[str] = Field(default_factory=list)
