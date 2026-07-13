---
title: Compatibility
document_type: normative
status: NORMATIVE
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
  - docs/migrations/bankabil-to-inkreceipts.md
---
# Compatibility

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines what the current SDK keeps compatible and what it explicitly deprecates.

## Trust context
Compatibility policy constrains naming and protocol drift. It does not guarantee behavioral correctness by itself.

## Prerequisites
Required:
- knowledge of the current package and CLI names

## Minimal path
Prefer:
- `import inkreceipts`
- `python -m inkreceipts ...`

Treat:
- `import bankabil`
- `bankabil ...`
as deprecated compatibility shims.

## Expected artifact
The current line preserves a warning-emitting shim for `bankabil` while making `inkreceipts` canonical.

## Verify
Run the compatibility tests and inspect the migration guide.

## Expected verification
Deprecated shims still forward and warn in the current line.

## Failure demonstration
If canonical docs still describe `bankabil` as primary or the shim stops warning in `0.5.x`, the compatibility boundary is being violated.

## What this establishes
- The current naming and migration expectations.
- The requirement to analyze compatibility impact before changing the public surface.

## What this does not establish
- Permanent support for deprecated names.
- Cross-major compatibility guarantees.

## Production considerations
Keep the shim compatibility-tested through the remaining `0.x` line, but do not add new primary docs or features under the deprecated name.

## Related specifications
- [Bankabil to Ink Receipts migration](../migrations/bankabil-to-inkreceipts.md)
- [Reference Python API](../reference/python.md)

## Integrity metadata
- Compatibility evidence: `tests/test_bankabil_compatibility.py`
