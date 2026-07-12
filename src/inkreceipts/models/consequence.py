from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class Consequence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str = Field(min_length=1)
    economic_value: Decimal | None = None
    currency: str = Field(default="USD", min_length=3, max_length=3)
    summary: str | None = None
    operational_consequence: str | None = None

    @field_serializer("economic_value", when_used="json")
    def serialize_value(self, value: Decimal | None) -> str | None:
        return None if value is None else f"{value:.2f}"
