---
title: CLI Reference
document_type: reference
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_generated_artifacts.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/compatibility-policy.md
---
# CLI Reference

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the current CLI surface and points to generated help output as the authoritative evidence.

## Trust context
CLI help describes interface shape only. Trust properties depend on the receipt and signer used at runtime.

## Prerequisites
Required:
- installed CLI entry point

## Minimal path
```bash
inkreceipts --help
```

## Expected artifact
The generated help output lists the canonical commands and options for the current working tree. Verification-oriented commands also expose JSON envelopes with `command`, `exit_code`, `generated_at`, `core_version`, and `subject` metadata around the structured result payload.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
`docs/generated/cli-help.txt` stays synchronized with the current CLI behavior.

## Failure demonstration
If a command name, help string, or option surface changes without regenerating `docs/generated/cli-help.txt`, the artifact drift check fails.

## What this establishes
- The documented CLI surface is generated from execution.
- Drift between help text and reference docs is detectable.
- Machine-readable verification output is versioned and envelope-wrapped for automation.

## What this does not establish
- That every command succeeds in every environment.
- That help output alone captures all protocol requirements.

## Production considerations
CLI capture runs from an isolated working directory with the canonical `src/` package on `PYTHONPATH`.

## Related specifications
- [Compatibility policy](../rely-on-it/compatibility-policy.md)

## Integrity metadata
- Generated source: `docs/generated/cli-help.txt`
