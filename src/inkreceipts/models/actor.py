from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Actor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization: str = Field(min_length=1)
    service: str = Field(min_length=1)
    model: str = Field(min_length=1)
    environment: str = Field(default="production", min_length=1)
    model_provider: str | None = None
    model_family: str | None = None
    model_version: str | None = None
    agent_framework: str | None = None
    policy_version: str | None = None
    instruction_set_reference: str | None = None
