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
  - docs/rely-on-it/compatibility-policy.md
---
# Contributing

Before opening a pull request:
- install the project in a clean virtual environment
- run `python scripts/generate_docs_artifacts.py`
- run `python scripts/check_docs.py`
- run `pytest -q`

Every public behavior change must include:
- documentation impact
- a positive example
- a negative example
- trust-boundary language when signing, verification, or disclosure changes
- migration notes when compatibility changes
