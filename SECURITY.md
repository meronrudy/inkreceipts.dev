---
title: Security Policy
document_type: operational
status: VERIFIED
owner: security
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests: []
related_examples: []
related_specs:
  - docs/rely-on-it/threat-model.md
  - docs/rely-on-it/trust-model.md
---
# Security Policy

Report vulnerabilities by opening a private security advisory on GitHub or by contacting `opensource@bankabil.com`.

Current support window:
- `0.5.x`: active development support
- `0.x` compatibility shims: best effort only

The local SDK verifies payload integrity and signature validity. It does not establish institutional identity by itself.
