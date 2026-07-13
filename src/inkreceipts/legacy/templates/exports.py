from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class MarkdownExport:
    id: str
    render_fn: Callable[[object], str]

    def render(self, receipt: object) -> str:
        return self.render_fn(receipt)


__all__ = ["MarkdownExport"]
