from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CallableGenerator:
    id: str
    generate_fn: Callable[[Mapping[str, str]], Any]

    def generate(self, options: Mapping[str, str]) -> Any:
        return self.generate_fn(options)


def parse_extra_cli_args(args: list[str]) -> dict[str, str]:
    options: dict[str, str] = {}
    index = 0
    while index < len(args):
        token = args[index]
        if not token.startswith("--"):
            raise ValueError(f"unexpected positional argument {token!r}")
        key = token[2:].replace("-", "_")
        if not key:
            raise ValueError("empty option name is not allowed")
        if index + 1 < len(args) and not args[index + 1].startswith("--"):
            value = args[index + 1]
            index += 2
        else:
            value = "true"
            index += 1
        if key in options:
            options[key] = f"{options[key]},{value}"
        else:
            options[key] = value
    return options


__all__ = ["CallableGenerator", "parse_extra_cli_args"]
