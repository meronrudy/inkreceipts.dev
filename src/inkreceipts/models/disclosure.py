from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class DisclosureLineage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_action: str
    source_profile: str
    source_parent_count: int = Field(ge=0)


class DisclosureManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_receipt_id: str = Field(min_length=1)
    source_sha256: str = Field(min_length=64, max_length=64)
    derived_receipt_id: str = Field(min_length=1)
    derived_sha256: str = Field(min_length=64, max_length=64)
    disclosed_fields: list[str] = Field(default_factory=list)
    lineage: DisclosureLineage
