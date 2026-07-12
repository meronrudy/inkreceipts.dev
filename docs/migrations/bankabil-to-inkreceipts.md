---
title: Bankabil to Ink Receipts Migration
document_type: guide
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_bankabil_compatibility.py
related_examples: []
related_specs:
  - docs/rely-on-it/compatibility-policy.md
---
# Bankabil to Ink Receipts Migration

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This guide moves consumers from the deprecated `bankabil` import and CLI surface to `inkreceipts`.

## Trust context
Migration changes naming and compatibility behavior only. It does not change trust semantics by itself.

## Prerequisites
Required:
- a codebase currently using `bankabil`

## Minimal path
Replace:
- `import bankabil` with `import inkreceipts`
- `bankabil ...` with `inkreceipts ...`

## Expected artifact
The application uses the canonical package and CLI while the deprecated shim remains available on the published schedule:
- `0.5.x`: shim supported and warning-emitting
- `0.6.x`: shim compatibility-only
- `0.7.x`: final compatibility line
- `1.0.0`: shim removed

## Verify
Run compatibility tests and confirm the deprecated CLI warns while still forwarding.

## Expected verification
`tests/test_bankabil_compatibility.py` passes and the deprecation warning is visible.

## Failure demonstration
If a codebase still depends on `bankabil` after the shim is removed, imports or commands fail immediately.

## What this establishes
- The canonical developer surface is `inkreceipts`.
- The shim still exists for the current compatibility window.

## What this does not establish
- Permanent support for the old naming surface.
- Behavioral equivalence across unrelated future refactors.

## Production considerations
Complete the migration before `1.0.0` removes the shim. Do not start new integrations on `bankabil` during the `0.6.x` or `0.7.x` lines.

## Related specifications
- [Compatibility policy](../rely-on-it/compatibility-policy.md)

## Integrity metadata
- Compatibility evidence: `tests/test_bankabil_compatibility.py`
