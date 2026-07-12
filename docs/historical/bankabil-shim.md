---
title: Bankabil Shim History
document_type: explanatory
status: HISTORICAL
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
# Bankabil Shim History

Status: HISTORICAL  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page records why the `bankabil` import and CLI still exist and why they are no longer canonical.

## Trust context
Historical compatibility information does not change the current trust model or receipt semantics.

## Prerequisites
Required:
- none

## Minimal path
Read this page only if you maintain older integrations or need migration context.

## Expected artifact
The deprecated `bankabil` package forwards to `inkreceipts` while emitting warnings through the `0.x` line. The published retirement schedule is `0.5.x` supported, `0.6.x` compatibility-only, `0.7.x` final compatibility line, `1.0.0` removed.

## Verify
Run `python -m bankabil --version` from a clean environment and confirm the deprecation warning appears.

## Expected verification
Compatibility tests confirm that the shim still forwards and warns.

## Failure demonstration
If the shim stops warning or diverges from the canonical package unexpectedly, compatibility guarantees become ambiguous.

## What this establishes
- `bankabil` remains only as a compatibility shim in the current line.
- The shim has a finite retirement schedule rather than indefinite support.

## What this does not establish
- Long-term support for the old brand or surface.

## Production considerations
Migrate active users to `inkreceipts` before `1.0.0` removes the shim.

## Related specifications
- [Compatibility policy](../rely-on-it/compatibility-policy.md)

## Integrity metadata
- Compatibility evidence: `tests/test_bankabil_compatibility.py`
