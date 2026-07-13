---
title: Build With It
document_type: guide
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_api.py
  - tests/test_workflows.py
related_examples:
  - examples/01_recommendation
  - examples/10_fastapi_integration
related_specs:
  - docs/rely-on-it/receipt-specification.md
  - docs/rely-on-it/underwriting-profile.md
---
# Build With It

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This section organizes the SDK by the consequential underwriting task a developer is implementing.

## Trust context
These guides describe local SDK behavior and its limits. They do not add hosted trust services or workflow orchestration.

## Prerequisites
Required:
- editable install
- familiarity with the proof loop

## Minimal path
- [Recommendation](recommendation.md)
- [Quote](quote.md)
- [Referral](referral.md)
- [Override](override.md)
- [Bind](bind.md)
- [Chains](chains.md)
- [Disclosure](disclosure.md)
- [Evidence](evidence.md)
- [Geospatial calculations](geospatial.md)
- [Replay](replay.md)
- [Signing](signing.md)
- [FastAPI integration](fastapi.md)
- [CI and regression evidence](ci.md)

## Expected artifact
Each guide maps one concrete task to the current SDK surface instead of routing everything through broad model or workflow overview pages.

## Verify
```bash
python scripts/check_docs.py
```

## Expected verification
The canonical build surface exposes thirteen task-first guides that match the site route model and point to runnable evidence where available.

## Failure demonstration
If a guide links to stale example paths, missing canonical pages, or unsupported product claims, the section stops being a reliable implementation surface.

## What this establishes
- The SDK can be adopted task by task.
- The docs surface matches the current route and example layout.

## What this does not establish
- That every guide is equivalent to a complete production integration playbook.
- That the repo is a hosted platform or workflow engine.

## Production considerations
Treat the build guides as local integration references. External trust, registry, and operating-model decisions remain outside this section.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Underwriting profile](../rely-on-it/underwriting-profile.md)

## Integrity metadata
- Build guides referenced by homepage task cards and `/build/*` routes
- Example roots: `examples/01_recommendation` through `examples/10_fastapi_integration`
