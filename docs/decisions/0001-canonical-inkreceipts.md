---
title: ADR 0001 Canonical Ink Receipts Naming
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
  - tests/test_bankabil_compatibility.py
related_examples: []
related_specs:
  - docs/rely-on-it/compatibility-policy.md
---
# ADR 0001 Canonical Ink Receipts Naming

## Status
Accepted.

## Context
The repo carried a Bankabil-first surface while the product strategy required a developer-first `inkreceipts` identity.

## Decision
Make `inkreceipts` canonical for package name, import, CLI, and documentation. Keep `bankabil` only as a deprecated shim during the `0.x` line.

## Alternatives considered
- keep dual-canonical naming
- keep Bankabil canonical and document Ink Receipts as an alias

## Consequences
Docs, examples, and generated outputs must prefer `inkreceipts`. Compatibility tests must preserve the shim until removal.

## Evidence
`tests/test_bankabil_compatibility.py`

## Review trigger
Review when planning `1.0` shim removal.
