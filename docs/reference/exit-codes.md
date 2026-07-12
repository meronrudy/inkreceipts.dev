---
title: Exit Codes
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
  - tests/test_cli.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/compatibility-policy.md
---
# Exit Codes

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page documents the current CLI exit-code contract used by examples and CI.

## Trust context
Exit codes report command success or failure only. They do not replace structured verification findings.

## Prerequisites
Required:
- CLI access

## Minimal path
Run a passing verification command and a failing tamper verification command.

## Expected artifact
Current exit-code behavior:
- `0`: command succeeded or verification passed
- `2`: invalid CLI usage or malformed input
- `3`: schema or declared profile is invalid
- `4`: payload integrity failed
- `5`: signature verification failed
- `6`: warning or trust policy was escalated with `--fail-on`
- `7`: unsupported profile or template target
- `10`: internal command error

## Verify
Use the CLI smoke tests in `tests/test_cli.py`.

## Expected verification
Passing and failing commands return the documented codes during automated tests.

## Failure demonstration
If a failing verification returns `0`, CI must fail because downstream automation would treat a broken artifact as successful.

## What this establishes
- The current automation contract for command exit status.
- The distinction between schema, integrity, signature, warning, and unsupported-profile failures.

## What this does not establish
- All reasons for failure without reading structured output.
- Future stability beyond the compatibility policy.

## Production considerations
Use exit codes for control flow and verification findings for diagnosis. Use `--fail-on warning` or `--fail-on trust-unknown` when warnings or incomplete trust context must stop automation.

## Related specifications
- [Compatibility policy](../rely-on-it/compatibility-policy.md)

## Integrity metadata
- CLI evidence: `tests/test_cli.py`
