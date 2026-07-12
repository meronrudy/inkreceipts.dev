from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import inkreceipts as _ink
from inkreceipts.cli import main

globals().update({name: value for name, value in vars(_ink).items() if not name.startswith("__")})
__all__ = getattr(_ink, "__all__", [])


if __name__ == "__main__":
    raise SystemExit(main())
