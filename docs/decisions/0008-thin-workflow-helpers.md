---
title: ADR 0008 Thin Workflow Helpers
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
  - tests/test_workflows.py
related_examples:
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/underwriting-profile.md
---
# ADR 0008 Thin Workflow Helpers

## Status
Accepted.

## Context
Workflow helpers needed to improve ergonomics without becoming hidden policy engines.

## Decision
Keep recommendation, quote, referral, override, and bind helpers thin wrappers around the shared receipt constructor.

## Alternatives considered
- heavy framework-style orchestration helpers

## Consequences
Application logic remains in the host system and helpers stay easy to reason about.

## Evidence
`tests/test_workflows.py`

## Review trigger
Review if helper-specific logic begins to dominate the shared constructor.
