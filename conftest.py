from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

for name in list(sys.modules):
    if not (name == "inkreceipts" or name.startswith("inkreceipts.") or name == "bankabil" or name.startswith("bankabil.")):
        continue
    module = sys.modules.get(name)
    module_file = getattr(module, "__file__", "") or ""
    if module_file and not module_file.startswith(str(SRC)):
        sys.modules.pop(name, None)
