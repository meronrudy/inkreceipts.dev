---
title: Install
document_type: guide
status: VERIFIED
owner: developer-experience
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_cli.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/compatibility.md
---
# Install

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page installs the local SDK and exposes the canonical `inkreceipts` CLI and import surface.

## Trust context
Installation proves package access only. It does not provision institutional trust or remote signer infrastructure.

## Prerequisites
Required:
- Python `3.11+`
- a writable virtual environment

Optional:
- Node/npm if you intend to work on the docs site

## Minimal path
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m inkreceipts --help
```

Windows PowerShell activation:

```powershell
.venv\Scripts\Activate.ps1
```

## Expected artifact
The repository installs in editable mode and the `python -m inkreceipts` entry point resolves from `src/`.

## Verify
```bash
python -m inkreceipts --version
python -m inkreceipts --help
```

## Expected verification
The version command returns the current package version and the help output shows the canonical command surface.

## Failure demonstration
If the module import fails, the CLI is missing, or the help output does not render, the local SDK boundary is not usable.

## What this establishes
- The canonical package name is `inkreceipts`.
- The repository can be used locally without a hosted control plane.

## What this does not establish
- That the full repo-wide toolchain is healthy.
- That the current working tree is production-ready.

## Production considerations
`python scripts/check_repository.py` is the repo-wide gate. It expects Python `3.11+`, Node `22`, npm, and a clean generated-artifact state.

## Related specifications
- [Compatibility](../rely-on-it/compatibility.md)
- [Reference CLI](../reference/cli.md)

## Integrity metadata
- CLI help artifact: `docs/generated/cli-help.txt`
- Compatibility shim coverage: `tests/test_bankabil_compatibility.py`
