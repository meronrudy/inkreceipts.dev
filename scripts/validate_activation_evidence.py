from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence" / "activation"
RUN_FILES = [EVIDENCE_DIR / f"run-{index:03d}.yaml" for index in range(1, 6)]
REQUIRED_FILES = [
    EVIDENCE_DIR / "protocol.md",
    EVIDENCE_DIR / "evaluator-template.yaml",
    EVIDENCE_DIR / "observed-failures.yaml",
    EVIDENCE_DIR / "remediation-log.md",
    EVIDENCE_DIR / "summary.json",
    *RUN_FILES,
]


def _read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _load_runs() -> list[dict]:
    return [_read_yaml(path) for path in RUN_FILES]


def _load_failures() -> list[dict]:
    payload = _read_yaml(EVIDENCE_DIR / "observed-failures.yaml")
    return payload.get("failures", [])


def _load_summary() -> dict:
    return json.loads((EVIDENCE_DIR / "summary.json").read_text(encoding="utf-8"))


def _validate_required_files(errors: list[str]) -> None:
    for path in REQUIRED_FILES:
        if not path.exists():
            errors.append(f"missing required activation evidence file: {path.relative_to(ROOT)}")


def _validate_run_schema(run: dict, errors: list[str]) -> None:
    required_keys = {
        "schema_version",
        "run_id",
        "evaluator",
        "environment",
        "timing",
        "steps",
        "assistance",
        "undocumented_requirements",
        "failure_points",
        "result",
    }
    missing = sorted(required_keys - set(run))
    if missing:
        errors.append(f"{run.get('run_id', 'unknown run')}: missing keys {', '.join(missing)}")
        return

    if run["schema_version"] != "1":
        errors.append(f"{run['run_id']}: schema_version must be '1'")

    if run["result"]["outcome"] not in {"pending", "pass", "fail"}:
        errors.append(f"{run['run_id']}: result.outcome must be pending, pass, or fail")

    if run["result"]["outcome"] == "pass":
        if not run["result"]["completed"]:
            errors.append(f"{run['run_id']}: passing runs must set result.completed=true")
        if not run["result"]["unaided"]:
            errors.append(f"{run['run_id']}: passing runs must set result.unaided=true")
        if not run["result"]["under_thirty_minutes"]:
            errors.append(f"{run['run_id']}: passing runs must set result.under_thirty_minutes=true")


def _compute_summary(runs: list[dict], failures: list[dict]) -> dict:
    successful_runs = [run for run in runs if run["result"]["outcome"] == "pass"]
    failed_runs = [run for run in runs if run["result"]["outcome"] == "fail"]
    elapsed_values = [run["timing"]["elapsed_seconds"] for run in successful_runs]
    maintainer_interventions = sum(len(run["assistance"]["interventions"]) for run in runs)
    open_blocking_failures = sum(
        1
        for failure in failures
        if failure.get("severity") == "blocking" and failure.get("status") != "resolved"
    )
    recommended_status = (
        "verified"
        if len(successful_runs) >= 5 and maintainer_interventions == 0 and open_blocking_failures == 0
        else "ready"
    )

    return {
        "schema_version": "1",
        "protocol": "Q-003",
        "total_runs": len(runs),
        "successful_unfamiliar_evaluators": len(successful_runs),
        "failed_runs_retained": len(failed_runs),
        "median_elapsed_seconds": int(statistics.median(elapsed_values)) if elapsed_values else 0,
        "maximum_elapsed_seconds": max(elapsed_values) if elapsed_values else 0,
        "maintainer_interventions": maintainer_interventions,
        "open_blocking_failures": open_blocking_failures,
        "capability": "IR-CAP-008",
        "recommended_status": recommended_status,
    }


def _validate_failures(failures: list[dict], errors: list[str]) -> None:
    seen_ids: set[str] = set()
    for failure in failures:
        failure_id = failure.get("id")
        if not failure_id:
            errors.append("observed-failures.yaml: every failure requires an id")
            continue
        if failure_id in seen_ids:
            errors.append(f"observed-failures.yaml: duplicate failure id {failure_id}")
        seen_ids.add(failure_id)
        if "status" not in failure:
            errors.append(f"observed-failures.yaml: {failure_id} missing status")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate activation evidence.")
    parser.add_argument("--allow-incomplete", action="store_true", help="Allow fewer than five successful evaluator runs.")
    args = parser.parse_args(argv)

    errors: list[str] = []
    _validate_required_files(errors)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    runs = _load_runs()
    failures = _load_failures()
    summary = _load_summary()

    for run in runs:
        _validate_run_schema(run, errors)
    _validate_failures(failures, errors)

    computed = _compute_summary(runs, failures)
    if summary != computed:
        errors.append("summary.json does not match activation run and failure records")

    if not args.allow_incomplete:
        if computed["successful_unfamiliar_evaluators"] < 5:
            errors.append("fewer than five successful unfamiliar evaluators recorded")
        if computed["open_blocking_failures"] != 0:
            errors.append("blocking activation failures remain open")
        if computed["recommended_status"] != "verified":
            errors.append("activation evidence is not ready for verified status")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    print("activation evidence: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
