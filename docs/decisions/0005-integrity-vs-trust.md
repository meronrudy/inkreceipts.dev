---
title: ADR 0005 Integrity Versus Trust
document_type: decision
status: VERIFIED
owner: security
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_api.py
  - tests/test_cli.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/trust-model.md
---
# ADR 0005 Integrity Versus Trust

## Status
Accepted.

## Context
Cryptographic validity was at risk of being misread as institutional trust.

## Decision
Report payload integrity, signature validity, signer identity status, and institutional trust status separately.

## Alternatives considered
- a single “authentic” success state

## Consequences
Docs and CLI output must avoid shorthand that collapses cryptography into trust.

## Evidence
`docs/generated/verify-pass.txt`

## Review trigger
Review when an external trust source or registry is introduced.
