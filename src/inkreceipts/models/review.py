from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .enums import ReviewStatus


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")

    required: bool
    status: ReviewStatus
    reviewer: str | None = None
    reason_code: str | None = None
    summary: str | None = None

    @property
    def complete(self) -> bool:
        return self.status in {ReviewStatus.COMPLETED, ReviewStatus.NOT_REQUIRED, ReviewStatus.OVERRIDDEN}
