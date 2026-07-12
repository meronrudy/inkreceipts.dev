---
title: Compatibility Policy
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
# Compatibility Policy

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines what the current SDK keeps compatible and what it explicitly deprecates.

## Trust context
Compatibility policy constrains naming and protocol drift. It does not by itself guarantee behavioral correctness.

## Prerequisites
Required:
- knowledge of current package and CLI names

## Minimal path
Prefer:
- `import inkreceipts`
- `inkreceipts ...`

Treat:
- `import bankabil`
- `bankabil ...`
as deprecated compatibility shims.

## Expected artifact
The current line preserves a warning-emitting shim for `bankabil` while making `inkreceipts` canonical. The removal schedule is explicit:
- `0.5.x`: shim remains supported and tested, with deprecation warnings on import and CLI use
- `0.6.x`: shim remains compatibility-only; no new documentation treats it as canonical
- `0.7.x`: final compatibility line; migration is expected to be complete before the next major release
- `1.0.0`: `bankabil` package and CLI are removed

## Verify
Run the compatibility tests and the migration example.

## Expected verification
Deprecated shims still forward and warn in the current line.

## Failure demonstration
If canonical docs or generated outputs still describe Bankabil as the primary surface, the compatibility policy is being violated.

## What this establishes
- The current naming and migration expectations.
- The requirement to analyze compatibility impact before changing the public surface.
- The version-by-version schedule for removing the deprecated `bankabil` surface.

## What this does not establish
- Permanent support for deprecated names.
- Cross-major compatibility guarantees.

## Production considerations
Remove the shim at `1.0.0`. Keep the shim warning-emitting and compatibility-tested throughout `0.5.x` to `0.7.x`, but do not add new primary documentation or new feature surfaces under the deprecated name.

## Related specifications
- [Bankabil to Ink Receipts migration](../migrations/bankabil-to-inkreceipts.md)

## Integrity metadata
- Compatibility evidence: `tests/test_bankabil_compatibility.py`
