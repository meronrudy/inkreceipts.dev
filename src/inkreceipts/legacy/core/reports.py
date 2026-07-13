from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..version import core_version


def _subject_metadata(subject: str | Path | None = None, *, profile: str | None = None, template_id: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if subject is not None:
        payload["subject"] = str(subject)
    if profile is not None:
        payload["profile"] = profile
    if template_id is not None:
        payload["template_id"] = template_id
    return payload


def build_command_envelope(
    command: str,
    exit_code: int,
    payload: Mapping[str, Any],
    *,
    subject: str | Path | None = None,
    profile: str | None = None,
    template_id: str | None = None,
) -> dict[str, Any]:
    envelope = {
        "command": command,
        "exit_code": exit_code,
        "generated_at": datetime.now(UTC).isoformat(),
        "core_version": core_version(),
        **_subject_metadata(subject, profile=profile, template_id=template_id),
    }
    envelope.update(payload)
    return envelope


__all__ = ["build_command_envelope"]
