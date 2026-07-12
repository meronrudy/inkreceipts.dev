---
title: ADR 0006 Detached Evidence by Default
document_type: decision
status: VERIFIED
owner: security-privacy
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_api.py
related_examples:
  - examples/09_redacted_external_receipt
related_specs:
  - docs/rely-on-it/privacy-model.md
---
# ADR 0006 Detached Evidence by Default

## Status
Accepted.

## Context
Receipts needed to be portable without embedding raw sensitive underwriting data.

## Decision
Use evidence references and hashes as the default public pattern instead of raw embedded evidence.

## Alternatives considered
- embedding raw documents in receipts

## Consequences
Disclosure and privacy guidance focus on references, hashes, and restricted sharing.

## Evidence
`examples/09_redacted_external_receipt`

## Review trigger
Review when a stronger detached evidence protocol becomes necessary.
