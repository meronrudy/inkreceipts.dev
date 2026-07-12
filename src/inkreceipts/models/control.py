from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .enums import ControlStatus


class Control(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    status: ControlStatus
    detail: str | None = None
