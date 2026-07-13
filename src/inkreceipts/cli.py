from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .api import compare, demo, doctor, gate, verify
from .version import VERSION


def _print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def _render_verification(report: dict[str, Any]) -> str:
    lines = [
        f"Receipt: {report['receipt_id']}",
        f"Status: {report['status']}",
        f"Decision: {report['decision']}",
        f"Signature valid: {report['signature_valid']}",
        f"Issuer trusted: {report['issuer_trusted']}",
        f"Payload hash matches: {report['payload_hash_matches']}",
    ]
    if report.get("reasons"):
        lines.append("Reasons: " + ", ".join(report["reasons"]))
    if report.get("findings"):
        lines.append("Findings:")
        for finding in report["findings"]:
            lines.append(f"  - {finding['severity']} {finding['code']}: {finding['message']}")
    return "\n".join(lines)


def _render_gate(result: dict[str, Any]) -> str:
    verification = result["verification"]
    lines = [
        f"Receipt: {result['receipt']['receipt_id']}",
        f"Manifest: {result['manifest']['manifest_hash']['digest']}",
        f"Decision: {result['receipt']['decision']}",
        f"Verification status: {verification['status']}",
    ]
    if result.get("artifacts_written"):
        lines.append("Artifacts written:")
        lines.extend(f"  - {path}" for path in result["artifacts_written"])
    return "\n".join(lines)


def _render_compare(result: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"Comparable: {result['comparable']}",
            f"Same action: {result['same_action']}",
            f"Same manifest: {result['same_manifest']}",
            f"Same policy: {result['same_policy']}",
            f"Same model: {result['same_model']}",
            f"Same decision: {result['same_decision']}",
        ]
    )


def _render_doctor(result: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"Status: {result['status']}",
            f"Version: {result['version']}",
            "Built-in adapters: " + ", ".join(result["built_in_adapters"]),
            f"Plugin runtime: {result['plugin_runtime']}",
            f"Py bridge: {result['py_bridge']}",
            f"Signer: {result['signer']}",
        ]
    )


def _result_exit_code(status: str) -> int:
    return 0 if status == "pass" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="inkreceipts", description="Thin-waist receipt host for normalized model evidence.")
    parser.add_argument("--version", action="version", version=f"inkreceipts {VERSION}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo_parser = subparsers.add_parser("demo", help="Run the built-in deterministic demo flow.")
    demo_parser.add_argument("--out", type=Path, help="Write generated artifacts to this directory.")
    demo_parser.add_argument("--format", choices=("text", "json"), default="text")

    gate_parser = subparsers.add_parser("gate", help="Normalize evidence, evaluate policy, and issue a receipt.")
    gate_parser.add_argument("request", help="Gate request JSON or path.")
    gate_parser.add_argument("--out", type=Path, help="Write generated artifacts to this directory.")
    gate_parser.add_argument("--format", choices=("text", "json"), default="text")

    verify_parser = subparsers.add_parser("verify", help="Verify an issued receipt.")
    verify_parser.add_argument("receipt", help="Receipt JSON or path.")
    verify_parser.add_argument("--format", choices=("text", "json"), default="text")

    compare_parser = subparsers.add_parser("compare", help="Compare two verified receipts.")
    compare_parser.add_argument("left", help="Left receipt JSON or path.")
    compare_parser.add_argument("right", help="Right receipt JSON or path.")
    compare_parser.add_argument("--format", choices=("text", "json"), default="text")

    doctor_parser = subparsers.add_parser("doctor", help="Report host/runtime readiness.")
    doctor_parser.add_argument("--format", choices=("text", "json"), default="text")

    return parser


def run(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "demo":
        result = demo(out=args.out)
        if args.format == "json":
            _print_json(result)
        else:
            print(_render_gate(result))
        return _result_exit_code(result["verification"]["status"])

    if args.command == "gate":
        result = gate(args.request, out=args.out)
        if args.format == "json":
            _print_json(result)
        else:
            print(_render_gate(result))
        return _result_exit_code(result["verification"]["status"])

    if args.command == "verify":
        result = verify(args.receipt)
        if args.format == "json":
            _print_json(result)
        else:
            print(_render_verification(result))
        return _result_exit_code(result["status"])

    if args.command == "compare":
        result = compare(args.left, args.right)
        if args.format == "json":
            _print_json(result)
        else:
            print(_render_compare(result))
        return 0 if result["comparable"] else 1

    if args.command == "doctor":
        result = doctor()
        if args.format == "json":
            _print_json(result)
        else:
            print(_render_doctor(result))
        return 0 if result["status"] == "ready" else 1

    parser.error(f"unsupported command {args.command!r}")
    return 2


def main(argv: list[str] | None = None) -> None:
    raise SystemExit(run(argv))


if __name__ == "__main__":
    main(sys.argv[1:])
