from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ParentReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    receipt_id: str = Field(min_length=1)
    sha256: str = Field(min_length=64, max_length=64)
