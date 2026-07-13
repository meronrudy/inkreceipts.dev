from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class NoopTemplateUpgrade:
    id: str
    description: str
    apply_fn: Callable[[Path], None] | None = None

    def apply(self, project_dir: Path) -> None:
        if self.apply_fn is not None:
            self.apply_fn(project_dir)


__all__ = ["NoopTemplateUpgrade"]
