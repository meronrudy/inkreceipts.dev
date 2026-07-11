from __future__ import annotations

from typing import Optional, Sequence

from bankabil.cli import build_parser as _build_parser
from bankabil.cli import main as _main


def build_parser():
    return _build_parser(prog="inkreceipts")


def main(argv: Optional[Sequence[str]] = None) -> int:
    return _main(argv=argv, prog="inkreceipts")
