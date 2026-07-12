from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ..constants import CANONICALIZATION_ALGORITHM, SIGNATURE_ALGORITHM
from .enums import TrustLevel


class Signature(BaseModel):
    model_config = ConfigDict(extra="forbid")

    algorithm: str = SIGNATURE_ALGORITHM
    key_id: str = Field(min_length=1)
    organization_id: str | None = None
    environment: str = Field(min_length=1)
    purpose: str = Field(min_length=1)
    issued_at: datetime
    expires_at: datetime | None = None
    trust_level: TrustLevel
    public_key: str | None = None
    value: str = Field(min_length=1)


class IntegrityMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    canonicalization: str = CANONICALIZATION_ALGORITHM
    payload_sha256: str = Field(default="", min_length=0, max_length=64)
    signature: Signature | None = None
    signed_payload: dict[str, Any] | None = None
