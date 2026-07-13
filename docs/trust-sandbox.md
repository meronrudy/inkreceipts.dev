---
title: Trust Sandbox
document_type: guide
status: ILLUSTRATIVE
owner: security
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_documentation.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/trust-model.md
---
# Trust Sandbox

Status: ILLUSTRATIVE
Applies to: `inkreceipts 0.5.x`
Profile: `delegated-authority-underwriting/0.1`
Owner: Security
Last verified: `2026-07-12` / `working-tree`

## Capability
This page describes the local trust-language sandbox used in docs and examples to avoid overstating institutional trust.

## Trust context
The sandbox is explicitly non-production. It models local development states only.

## Prerequisites
Required:
- familiarity with the verification trust fields

## Minimal path
Read this page alongside the trust model before rewording verification output or examples.

## Expected artifact
Docs and examples stay inside the allowed vocabulary for self-asserted identity, unavailable trust signals, expiry, and revocation state.

## Verify
```bash
python scripts/check_docs.py
```

## Expected verification
The page remains in the canonical corpus with the required metadata and section structure.

## Failure demonstration
If the docs start claiming real registry-backed institutional trust or production revocation semantics from the local sandbox, the wording is wrong even if the CLI still runs.

## What this establishes
- Which local trust states are safe to describe in docs.
- That local development signing is not the same thing as institutional trust.

## What this does not establish
- A production trust registry model.
- Legally meaningful revocation or acceptance semantics.

## Production considerations
Do not promote sandbox wording into production promises. Use it only to keep local examples explicit about their limits.

## Related specifications
- [Trust model](rely-on-it/trust-model.md)

## Integrity metadata
- Current allowed sandbox statuses: `SELF_ASSERTED`, `TRUSTED`, `UNKNOWN`, `EXPIRED`, `REVOKED`, `UNAVAILABLE`
