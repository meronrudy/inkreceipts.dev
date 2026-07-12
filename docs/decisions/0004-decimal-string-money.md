---
title: ADR 0004 Decimal String Money
document_type: decision
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_api.py
related_examples:
  - examples/02_straight_through_quote
related_specs:
  - docs/rely-on-it/underwriting-profile.md
---
# ADR 0004 Decimal String Money

## Status
Accepted.

## Context
Financial values could not safely use float semantics.

## Decision
Use `Decimal` internally and canonical string serialization for monetary fields.

## Alternatives considered
- floats
- integer minor units only

## Consequences
Schemas and examples must show stringified financial values such as `"18420.00"`.

## Evidence
`tests/test_api.py`

## Review trigger
Review when cross-language implementations require a stricter numeric canonicalization rule.
