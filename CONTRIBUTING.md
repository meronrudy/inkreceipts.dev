---
title: Contributing
document_type: operational
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_documentation.py
related_examples: []
related_specs:
  - docs/rely-on-it/compatibility.md
---
# Contributing

Before opening a pull request:
- create a clean virtual environment with `python -m venv .venv`
- activate it
- run `python -m pip install --upgrade pip`
- install the repo with `pip install -e ".[dev]"`
- run `pytest -q`

Unix-like shells:
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest -q
```

Windows PowerShell:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest -q
```

Clean-clone validation:
```bash
python scripts/check_repository.py
```

`check_repository.py` is the repo-wide validation gate for the Python package, site data, and TypeScript workspace.

Every public behavior change must include:
- documentation impact
- a positive example
- a negative example
- trust-boundary language when signing, verification, or disclosure changes
- migration notes when compatibility changes
