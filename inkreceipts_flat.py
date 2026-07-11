from __future__ import annotations

import inkreceipts as _ink
from inkreceipts.cli import main

globals().update({name: value for name, value in vars(_ink).items() if not name.startswith("__")})
__all__ = getattr(_ink, "__all__", [])


if __name__ == "__main__":
    raise SystemExit(main())
