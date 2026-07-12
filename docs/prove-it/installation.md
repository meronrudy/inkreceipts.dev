---
title: Installation
document_type: guide
status: VERIFIED
owner: developer-experience
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_examples.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/compatibility-policy.md
---
# Installation

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide installs the repository in a clean environment and prepares the CLI for the five-minute proof.

## Trust context
Installation establishes no trust properties. The first verifiable trust signal appears only after a receipt is signed and verified.

## Prerequisites
Required:
- Python `3.10+`
- `pip`

Development-only:
- a writable home directory for the local development key

## Minimal path
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
python scripts/check_repository.py --skip-site
inkreceipts --help
```

## Expected artifact
The editable install exposes the `inkreceipts` CLI and Python import surface from the `src/` package.

## Verify
```bash
inkreceipts --help
python -c "import inkreceipts; print(inkreceipts.__version__)"
```

## Expected verification
- CLI help prints the canonical `inkreceipts` commands
- the Python import resolves to version `0.5.1`

## Failure demonstration
If the install runs from an ambiguous repo-root package path instead of the canonical `src/` install, generated docs may capture stale Bankabil output instead of the new CLI surface.

## What this establishes
- The canonical package is importable.
- The CLI entry point is available from the environment.

## What this does not establish
- That signing works.
- That verification works.
- That any receipt has been produced yet.

## Production considerations
Use `pip install inkreceipts` after publication. Until then, repo verification uses `pip install -e ".[dev]"` plus `python scripts/check_repository.py`.

## Related specifications
- [CLI reference](../reference/cli.md)
- [Compatibility policy](../rely-on-it/compatibility-policy.md)

## Integrity metadata
- Generated CLI source: `docs/generated/cli-help.txt`
- Example source: `examples/00_five_minute_proof/main.py`
