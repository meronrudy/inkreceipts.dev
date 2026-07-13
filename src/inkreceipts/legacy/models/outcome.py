from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class Outcome(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(min_length=1)
    premium: Decimal | None = None
    limit: Decimal | None = None
    deductible: Decimal | None = None
    currency: str = Field(default="USD", min_length=3, max_length=3)
    destination: str | None = None
    reason_code: str | None = None
    subjectivities: list[str] = Field(default_factory=list)
    human_intervention: str | None = None
    incident_state: str | None = None

    @field_serializer("premium", "limit", "deductible", when_used="json")
    def serialize_decimal(self, value: Decimal | None) -> str | None:
        return None if value is None else f"{value:.2f}"
