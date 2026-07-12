from __future__ import annotations

import sys

from inkreceipts.cli import run


def main() -> None:
    raise SystemExit(run(sys.argv[1:], prog_name="bankabil", deprecated_cli=True))
