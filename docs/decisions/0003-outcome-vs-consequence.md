---
title: ADR 0003 Outcome and Consequence Separation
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
  - docs/rely-on-it/receipt-specification.md
---
# ADR 0003 Outcome and Consequence Separation

## Status
Accepted.

## Context
The SDK needed to distinguish decision payload from downstream business effect.

## Decision
Keep `Outcome` and `Consequence` as separate public objects.

## Alternatives considered
- one combined result object

## Consequences
Developers can represent a decision and its downstream effect separately in the receipt.

## Evidence
`tests/test_api.py`

## Review trigger
Review if design partners cannot express their workflow with the current split.
