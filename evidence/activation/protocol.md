# Activation Evaluation Protocol

The activation gate for `IR-CAP-008` measures whether an unfamiliar engineer can complete the issue, verify, tamper, and failure loop without undocumented setup.

Required run count: `5`

Measured steps:

1. Create an isolated virtual environment.
2. Install the repository with `pip install -e ".[dev]"`.
3. Issue a receipt through the documented proof path.
4. Verify the receipt.
5. Tamper with the receipt.
6. Observe precise tamper-failure output.

Recorded metrics:

- elapsed completion time
- active intervention time
- undocumented steps
- failure points
- whether maintainer assistance was required

Verification rule:

`IR-CAP-008` moves to `VERIFIED` only when five unfamiliar evaluators complete the loop, no undocumented mandatory setup remains, blocking failure points are remediated, and the retained evidence confirms successful unaided completion within thirty minutes.
