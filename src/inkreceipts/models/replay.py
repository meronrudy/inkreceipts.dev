from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from .authority import Authority
from .control import Control
from .consequence import Consequence
from .evidence import Evidence
from .outcome import Outcome
from .review import Review
from .actor import Actor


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
