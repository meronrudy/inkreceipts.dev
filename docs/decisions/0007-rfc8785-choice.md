---
title: ADR 0007 RFC 8785 Canonicalization Choice
document_type: decision
status: VERIFIED
owner: protocol
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_generated_artifacts.py
related_examples:
  - examples/07_targeted_tamper
related_specs:
  - docs/rely-on-it/canonicalization.md
---
# ADR 0007 RFC 8785 Canonicalization Choice

## Status
Accepted with implementation follow-through still required for full cross-language proof.

## Context
Cross-language verification needed a named canonicalization target instead of Python-specific JSON behavior.

## Decision
Adopt RFC 8785 JSON canonicalization as the intended protocol direction for signed payload bytes.

## Alternatives considered
- Python `json.dumps` as an undocumented de facto standard
- canonical CBOR first

## Consequences
Conformance vectors and independent verifier work become protocol requirements, not optional nice-to-have tasks.

## Evidence
`docs/rely-on-it/canonicalization.md`

## Review trigger
Review when the TypeScript verifier and published vectors are completed.
