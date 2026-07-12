from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .enums import EvidenceDisclosure


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str = Field(min_length=1)
    reference: str = Field(min_length=1)
    sha256: str = Field(min_length=64, max_length=64)
    media_type: str | None = None
    disclosure: EvidenceDisclosure = EvidenceDisclosure.RESTRICTED
    classification: str | None = None
    retention: str | None = None
    retrieval_source: str | None = None
    provenance: str | None = None
    completeness: str = Field(default="complete", min_length=1)
