from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class Authority(BaseModel):
    model_config = ConfigDict(extra="forbid")

    principal: str = Field(min_length=1)
    permitted_action: str = Field(min_length=1)
    profile: str = Field(min_length=1)
    limit: Decimal | None = None
    currency: str = Field(default="USD", min_length=3, max_length=3)
    approval_required: bool = False
    authority_source: str | None = None
    human_override_state: str | None = None

    @field_serializer("limit", when_used="json")
    def serialize_limit(self, value: Decimal | None) -> str | None:
        return None if value is None else f"{value:.2f}"
