from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from .actor import Actor
from .authority import Authority
from .consequence import Consequence
from .control import Control
from .evidence import Evidence
from .geospatial import GeospatialContext
from .outcome import Outcome
from .review import Review


class ReplayResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: str
    actor: Actor
    authority: Authority
    evidence: list[Evidence]
    controls: list[Control]
    review: Review
    outcome: Outcome
    consequence: Consequence
    geospatial: GeospatialContext | dict[str, object] | list[object] | str | int | float | bool | None = None
    python_snippet: str
    cli_snippet: str

    def __str__(self) -> str:
        return "\n".join(
            [
                "Python API",
                "```python",
                self.python_snippet,
                "```",
                "",
                "CLI",
                "```bash",
                self.cli_snippet,
                "```",
            ]
        )
