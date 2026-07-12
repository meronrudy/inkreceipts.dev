---
title: ADR 0002 Underwriting First Profile
document_type: decision
status: VERIFIED
owner: product-underwriting
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_workflows.py
related_examples:
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/underwriting-profile.md
---
# ADR 0002 Underwriting First Profile

## Status
Accepted.

## Context
The broad institutional abstraction surface diluted immediate usefulness for underwriting engineers.

## Decision
Make delegated-authority underwriting the first public profile and move broader abstractions out of the first-run path.

## Alternatives considered
- generic banking and legal surface
- multi-domain launch

## Consequences
Examples, docs, and workflow helpers use underwriting language directly.

## Evidence
`examples/01_recommendation` through `examples/06_complete_chain`

## Review trigger
Review when a second domain requires a separate versioned public profile.
