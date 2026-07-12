from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class MarkdownExport:
    id: str
    render_fn: Callable[[object], str]

    def render(self, receipt: object) -> str:
        return self.render_fn(receipt)


__all__ = ["MarkdownExport"]
