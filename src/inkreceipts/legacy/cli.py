from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import typer
from pydantic import ValidationError
from rich.console import Console

from . import __version__
from .api import diff as diff_receipts
from .api import doctor, issue, replay, validate, verify, verify_batch, verify_chain
from .constants import DEVELOPMENT_KEY_LABEL
from .crypto import EnvironmentSigner, EphemeralSigner, FileSigner, default_key_path, ensure_key_record, load_key_record
from .demo import demo
from .exit_codes import ExitCode, aggregate_exit_codes, command_envelope, verification_exit_code
from .geo import (
    build_geospatial,
    geodesic_direct,
    geodesic_inverse,
    geodesic_path_length,
    geodesic_radius_check,
)
from .models import VerificationStatus
from .render import (
    RenderContext,
    render_chain_verification,
    render_receipt,
    render_verification,
    render_verification_json,
)
from .render import explain as explain_report
from .schema import receipt_schema, underwriting_profile_schema
from .utils import json_dumps, parse_cli_value, parse_json_input, path_exists, set_path_value

app = typer.Typer(add_completion=False, help="Ink Receipts: signed, portable underwriting decision receipts.")
key_app = typer.Typer(help="Manage local signing keys.")
geo_app = typer.Typer(help="WGS84 geodesic helpers.")
app.add_typer(key_app, name="key")
app.add_typer(geo_app, name="geo")
console = Console(markup=False, emoji=False, soft_wrap=True, width=200)


def _resolve_signer(name: str, allow_insecure: bool):
    if name == "file":
        return FileSigner(allow_insecure=allow_insecure)
    if name == "ephemeral":
        return EphemeralSigner()
    if name == "environment":
        return EnvironmentSigner()
    raise typer.BadParameter(f"unsupported signer {name!r}")


def _load_json_option(name: str, value: str | None):
    if value is None:
        raise typer.BadParameter(f"{name} is required")
    try:
        return parse_json_input(value)
    except json.JSONDecodeError as exc:
        raise typer.BadParameter(f"{name} must be valid JSON or a path to JSON") from exc


def _parse_fail_on(value: str | None) -> str | None:
    if value is None:
        return None
    if value not in {"warning", "trust-unknown"}:
        raise typer.BadParameter("fail-on must be 'warning' or 'trust-unknown'")
    return value


def _parse_output_format(value: str) -> str:
    if value not in {"text", "json"}:
        raise typer.BadParameter("format must be 'text' or 'json'")
    return value


def _print_geo_payload(payload: dict[str, object]) -> None:
    console.print(json_dumps(payload))


def _subject_for_receipt(target: str | Path, report) -> dict[str, object]:
    subject: dict[str, object] = {
        "kind": "receipt",
        "receipt_id": report.receipt_id,
    }
    path = Path(str(target))
    if path_exists(path):
        subject["path"] = str(path)
    return subject


def _subject_for_path(target: Path, *, kind: str = "path", file_count: int | None = None) -> dict[str, object]:
    subject: dict[str, object] = {
        "kind": kind,
        "path": str(target),
    }
    if file_count is not None:
        subject["file_count"] = file_count
    return subject


def _print_json_envelope(
    *,
    command: str,
    exit_code: int,
    subject: dict[str, object],
    payload: dict[str, object],
    stable_output: bool,
) -> None:
    console.print(
        json_dumps(
            command_envelope(
                command=command,
                exit_code=exit_code,
                core_version=__version__,
                subject=subject,
                payload=payload,
                stable=stable_output,
            )
        )
    )


def _chain_exit_code(report) -> int:
    finding_codes = {finding.code for finding in report.findings}
    if "IR-CHAIN-007" in finding_codes:
        return int(ExitCode.UNSUPPORTED_PROFILE)
    receipt_exit_codes = [verification_exit_code(item) for item in report.receipt_reports]
    if receipt_exit_codes:
        receipt_exit = aggregate_exit_codes(receipt_exit_codes)
        if receipt_exit != int(ExitCode.PASS):
            return receipt_exit
    if report.status == VerificationStatus.WARNING:
        return int(ExitCode.WARNING)
    if report.status == VerificationStatus.FAIL:
        return int(ExitCode.PAYLOAD_INTEGRITY_FAILURE)
    return int(ExitCode.PASS)


@app.callback()
def main_callback(
    version: bool = typer.Option(False, "--version", help="Show version and exit.", is_eager=True),
) -> None:
    if version:
        console.print(f"inkreceipts {__version__}")
        raise typer.Exit(0)


@app.command("demo")
def demo_command(
    profile: str = typer.Argument("underwriting", help="Demo profile."),
    out: Path = typer.Option(Path("receipts"), "--out", help="Directory for generated demo artifacts."),
    signer: str = typer.Option("file", "--signer", help="Signer backend: file, ephemeral, environment."),
    allow_insecure_development_key: bool = typer.Option(
        False,
        "--allow-insecure-development-key",
        help="Allow file-based development signing outside development mode.",
    ),
    stable_output: bool = typer.Option(False, "--stable-output", hidden=True),
) -> None:
    result = demo(profile=profile, out_dir=out, signer=_resolve_signer(signer, allow_insecure_development_key))
    console.print(
        render_receipt(
            result.receipt,
            result.report,
            path=result.receipt_path,
            next_step=result.next_step,
            context=RenderContext(stable=stable_output),
        )
    )
    raise typer.Exit(verification_exit_code(result.report, fail_on="warning"))


@app.command("issue")
def issue_command(
    action: str = typer.Option(..., "--action", help="Underwriting action."),
    actor_json: str = typer.Option(..., "--actor-json", help="Actor JSON or path."),
    authority_json: str = typer.Option(..., "--authority-json", help="Authority JSON or path."),
    evidence_json: str = typer.Option(..., "--evidence-json", help="Evidence list JSON or path."),
    controls_json: str = typer.Option(..., "--controls-json", help="Controls list JSON or path."),
    review_json: str = typer.Option(..., "--review-json", help="Review JSON or path."),
    outcome_json: str = typer.Option(..., "--outcome-json", help="Outcome JSON or path."),
    consequence_json: str = typer.Option(..., "--consequence-json", help="Consequence JSON or path."),
    geospatial_json: str | None = typer.Option(None, "--geospatial-json", help="Geospatial JSON or path."),
    parents_json: str | None = typer.Option(None, "--parents-json", help="Parent receipt list JSON or path."),
    out: Path | None = typer.Option(None, "--out", help="Write receipt to this JSON path."),
    signer: str = typer.Option("file", "--signer", help="Signer backend: file, ephemeral, environment."),
    allow_insecure_development_key: bool = typer.Option(
        False,
        "--allow-insecure-development-key",
        help="Allow file-based development signing outside development mode.",
    ),
) -> None:
    receipt = issue(
        action=action,
        actor=_load_json_option("actor_json", actor_json),
        authority=_load_json_option("authority_json", authority_json),
        evidence=_load_json_option("evidence_json", evidence_json),
        controls=_load_json_option("controls_json", controls_json),
        review=_load_json_option("review_json", review_json),
        outcome=_load_json_option("outcome_json", outcome_json),
        consequence=_load_json_option("consequence_json", consequence_json),
        geospatial=_load_json_option("geospatial_json", geospatial_json) if geospatial_json else None,
        parents=_load_json_option("parents_json", parents_json) if parents_json else None,
        signer=_resolve_signer(signer, allow_insecure_development_key),
    )
    if out:
        receipt.write_json(out)
    report = receipt.verify()
    next_step = f"inkreceipts replay {out}" if out else None
    console.print(render_receipt(receipt, report, path=out, next_step=next_step))
    if not out:
        console.print(receipt.to_json_str())
    raise typer.Exit(verification_exit_code(report, fail_on="warning"))


@app.command("verify")
def verify_command(
    path: str = typer.Argument(..., help="Receipt path or inline JSON."),
    output_format: str = typer.Option("text", "--format", help="Verification output format: text or json."),
    mode: str = typer.Option("strict", "--mode", help="Verification mode: strict or legacy."),
    fail_on: str | None = typer.Option(None, "--fail-on", help="Escalate warning or trust-unknown results."),
    stable_output: bool = typer.Option(False, "--stable-output", hidden=True),
) -> None:
    output_format = _parse_output_format(output_format)
    fail_on = _parse_fail_on(fail_on)
    try:
        report = verify(path, mode=mode)
    except (FileNotFoundError, TypeError, ValidationError, ValueError, json.JSONDecodeError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    exit_code = verification_exit_code(report, fail_on=fail_on)
    if output_format == "json":
        _print_json_envelope(
            command="verify",
            exit_code=exit_code,
            subject=_subject_for_receipt(path, report),
            payload=render_verification_json(report),
            stable_output=stable_output,
        )
    else:
        console.print(render_verification(report, context=RenderContext(stable=stable_output)))
    raise typer.Exit(exit_code)


@app.command("verify-chain")
def verify_chain_command(
    path: Path = typer.Argument(..., help="Chain JSON file or directory of receipts."),
    mode: str = typer.Option("strict", "--mode", help="Verification mode: strict or legacy."),
) -> None:
    try:
        report = verify_chain(path, mode=mode)
    except (FileNotFoundError, TypeError, ValidationError, ValueError, json.JSONDecodeError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    console.print(render_chain_verification(report))
    raise typer.Exit(_chain_exit_code(report))


@app.command("explain")
def explain_command(path: str = typer.Argument(..., help="Receipt path or inline JSON.")) -> None:
    try:
        console.print(explain_report(verify(path)))
    except (FileNotFoundError, TypeError, ValidationError, ValueError, json.JSONDecodeError) as exc:
        raise typer.BadParameter(str(exc)) from exc


@app.command("replay")
def replay_command(path: str = typer.Argument(..., help="Receipt path or inline JSON.")) -> None:
    try:
        console.print(replay(path))
    except (FileNotFoundError, TypeError, ValidationError, ValueError, json.JSONDecodeError) as exc:
        raise typer.BadParameter(str(exc)) from exc


@app.command("tamper")
def tamper_command(
    path: Path = typer.Argument(..., help="Signed receipt JSON to mutate."),
    set_values: list[str] = typer.Option([], "--set", help="Mutation in dotted.path=value form."),
    out: Path | None = typer.Option(None, "--out", help="Output path."),
) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    changes: list[str] = []
    if not set_values:
        raise typer.BadParameter("at least one --set dotted.path=value mutation is required")
    for assignment in set_values:
        if "=" not in assignment:
            raise typer.BadParameter("--set values must be in dotted.path=value form")
        field_path, raw_value = assignment.split("=", 1)
        set_path_value(data, field_path, parse_cli_value(raw_value))
        changes.append(field_path)
    destination = out or path.with_name(f"{path.stem}-tampered{path.suffix}")
    destination.write_text(json_dumps(data) + "\n", encoding="utf-8")
    console.print(f"Tampered receipt written to {destination}")
    for change in changes:
        console.print(f"Changed path: {change}")
    console.print(f"Next step: inkreceipts verify {destination}")


@app.command("doctor")
def doctor_command(
    output_format: str = typer.Option("text", "--format", help="Doctor output format: text or json."),
    stable_output: bool = typer.Option(False, "--stable-output", hidden=True),
) -> None:
    output_format = _parse_output_format(output_format)
    context = RenderContext(stable=stable_output)
    report = doctor(context=context)
    exit_code = verification_exit_code(report, fail_on="warning")
    if output_format == "json":
        _print_json_envelope(
            command="doctor",
            exit_code=exit_code,
            subject={"kind": "environment"},
            payload=render_verification_json(report),
            stable_output=stable_output,
        )
    else:
        console.print(render_verification(report, context=context))
        for finding in report.findings:
            console.print(f"- {finding.code}: {finding.message}")
    raise typer.Exit(exit_code)


@geo_app.command("inverse")
def geo_inverse_command(
    from_lat: float = typer.Option(..., "--from-lat", help="Start latitude."),
    from_lon: float = typer.Option(..., "--from-lon", help="Start longitude."),
    to_lat: float = typer.Option(..., "--to-lat", help="End latitude."),
    to_lon: float = typer.Option(..., "--to-lon", help="End longitude."),
) -> None:
    payload = build_geospatial(
        points={
            "from": {"latitude": from_lat, "longitude": from_lon, "label": "From point"},
            "to": {"latitude": to_lat, "longitude": to_lon, "label": "To point"},
        },
        calculations=[
            geodesic_inverse(
                {"latitude": from_lat, "longitude": from_lon},
                {"latitude": to_lat, "longitude": to_lon},
                from_point_id="from",
                to_point_id="to",
            )
        ],
    )
    _print_geo_payload(payload.model_dump(mode="json"))


@geo_app.command("direct")
def geo_direct_command(
    from_lat: float = typer.Option(..., "--from-lat", help="Start latitude."),
    from_lon: float = typer.Option(..., "--from-lon", help="Start longitude."),
    azimuth_deg: float = typer.Option(..., "--azimuth-deg", help="Forward azimuth in degrees."),
    distance_m: float = typer.Option(..., "--distance-m", help="Distance in meters."),
) -> None:
    destination, calculation = geodesic_direct(
        {"latitude": from_lat, "longitude": from_lon},
        azimuth_deg=azimuth_deg,
        distance_m=distance_m,
        from_point_id="from",
        destination_point_id="destination",
        destination_label="Destination point",
    )
    payload = build_geospatial(
        points={
            "from": {"latitude": from_lat, "longitude": from_lon, "label": "From point"},
            "destination": destination,
        },
        calculations=[calculation],
    )
    _print_geo_payload(payload.model_dump(mode="json"))


@geo_app.command("path")
def geo_path_command(
    points_json: str = typer.Option(..., "--points-json", help="List of point objects as JSON or path."),
) -> None:
    points = _load_json_option("points_json", points_json)
    if not isinstance(points, list):
        raise typer.BadParameter("points_json must be a JSON array of point objects")
    point_map = {f"point_{index + 1}": point for index, point in enumerate(points)}
    payload = build_geospatial(
        points=point_map,
        calculations=[
            geodesic_path_length(
                points,
                point_ids=list(point_map),
            )
        ],
    )
    _print_geo_payload(payload.model_dump(mode="json"))


@geo_app.command("radius-check")
def geo_radius_check_command(
    center_lat: float = typer.Option(..., "--center-lat", help="Center latitude."),
    center_lon: float = typer.Option(..., "--center-lon", help="Center longitude."),
    target_lat: float = typer.Option(..., "--target-lat", help="Target latitude."),
    target_lon: float = typer.Option(..., "--target-lon", help="Target longitude."),
    radius_m: float = typer.Option(..., "--radius-m", help="Radius in meters."),
) -> None:
    payload = build_geospatial(
        points={
            "center": {"latitude": center_lat, "longitude": center_lon, "label": "Center point"},
            "target": {"latitude": target_lat, "longitude": target_lon, "label": "Target point"},
        },
        calculations=[
            geodesic_radius_check(
                {"latitude": center_lat, "longitude": center_lon},
                {"latitude": target_lat, "longitude": target_lon},
                radius_m=radius_m,
                center_point_id="center",
                target_point_id="target",
            )
        ],
    )
    _print_geo_payload(payload.model_dump(mode="json"))


@key_app.command("create")
def key_create(path: Path | None = typer.Option(None, "--path", help="Explicit key JSON path.")) -> None:
    target = ensure_key_record(path)
    console.print(f"{DEVELOPMENT_KEY_LABEL}")
    console.print(f"Key ready at {target}")


@key_app.command("inspect")
def key_inspect(path: Path | None = typer.Option(None, "--path", help="Explicit key JSON path.")) -> None:
    record = load_key_record(path or default_key_path())
    summary = {
        "label": record["label"],
        "key_id": record["key_id"],
        "environment": record["environment"],
        "trust_level": record["trust_level"],
        "purpose": record["purpose"],
        "path": str(path or default_key_path()),
    }
    console.print(json_dumps(summary))


@app.command("schema")
def schema_command(
    name: str = typer.Option("all", "--name", help="receipt, underwriting-profile, ai-risk-profile, or all."),
) -> None:
    if name == "receipt":
        console.print(json_dumps(receipt_schema()))
        return
    if name == "underwriting-profile":
        console.print(json_dumps(underwriting_profile_schema()))
        return
    if name == "ai-risk-profile":
        from .schema import ai_risk_profile_schema

        console.print(json_dumps(ai_risk_profile_schema()))
        return
    if name != "all":
        raise typer.BadParameter("schema name must be receipt, underwriting-profile, ai-risk-profile, or all")
    from .schema import ai_risk_profile_schema

    console.print(
        json_dumps(
            {
                "receipt": receipt_schema(),
                "underwriting_profile": underwriting_profile_schema(),
                "ai_risk_profile": ai_risk_profile_schema(),
            }
        )
    )


@app.command("validate")
def validate_command(
    path: Path = typer.Argument(..., help="Receipt file or directory."),
    output_format: str = typer.Option("text", "--format", help="Validation output format: text or json."),
    mode: str = typer.Option("strict", "--mode", help="Verification mode: strict or legacy."),
    fail_on: str | None = typer.Option(None, "--fail-on", help="Escalate warning or trust-unknown results."),
    stable_output: bool = typer.Option(False, "--stable-output", hidden=True),
) -> None:
    output_format = _parse_output_format(output_format)
    fail_on = _parse_fail_on(fail_on)
    results = validate(path, mode=mode)
    items: list[dict[str, object]] = []
    exit_codes: list[int] = []
    for file_path, ok, detail in results:
        status = "PASS" if ok else "FAIL"
        exit_code = int(ExitCode.PASS)
        verification_payload: dict[str, object] | None = None
        if not ok:
            exit_code = (
                int(ExitCode.UNSUPPORTED_PROFILE)
                if detail.startswith("unsupported profile")
                else int(ExitCode.SCHEMA_INVALID)
            )
        else:
            if detail == "legacy":
                status = "WARNING"
            if fail_on is not None:
                report = verify(file_path, mode=mode)
                verification_payload = render_verification_json(report)
                verify_exit = verification_exit_code(report, fail_on=fail_on)
                if verify_exit != int(ExitCode.PASS):
                    exit_code = verify_exit
                    status = "WARNING" if verify_exit == int(ExitCode.WARNING) else "FAIL"
        if output_format == "text":
            console.print(f"{status} {file_path} {detail}")
        item: dict[str, object] = {
            "path": str(file_path),
            "status": status,
            "exit_code": exit_code,
            "valid": ok,
            "detail": detail,
        }
        if verification_payload is not None:
            item["verification"] = verification_payload
        items.append(item)
        exit_codes.append(exit_code)
    overall_exit_code = aggregate_exit_codes(exit_codes)
    if output_format == "json":
        counts = {
            "files": len(items),
            "passed": sum(1 for item in items if item["status"] == "PASS"),
            "warnings": sum(1 for item in items if item["status"] == "WARNING"),
            "failed": sum(1 for item in items if item["status"] == "FAIL"),
        }
        _print_json_envelope(
            command="validate",
            exit_code=overall_exit_code,
            subject=_subject_for_path(path, file_count=len(items)),
            payload={"results": items, "counts": counts},
            stable_output=stable_output,
        )
    raise typer.Exit(overall_exit_code)


@app.command("verify-batch")
def verify_batch_command(
    path: Path = typer.Argument(..., help="Receipt file or directory."),
    output_format: str = typer.Option("text", "--format", help="Batch verification output format: text or json."),
    mode: str = typer.Option("strict", "--mode", help="Verification mode: strict or legacy."),
    fail_on: str | None = typer.Option(None, "--fail-on", help="Escalate warning or trust-unknown results."),
    stable_output: bool = typer.Option(False, "--stable-output", hidden=True),
) -> None:
    output_format = _parse_output_format(output_format)
    fail_on = _parse_fail_on(fail_on)
    reports = verify_batch(path, mode=mode)
    items: list[dict[str, object]] = []
    exit_codes: list[int] = []
    for file_path, report in reports:
        exit_code = verification_exit_code(report, fail_on=fail_on)
        if output_format == "text":
            console.print(f"{report.status.value} {file_path} exit={exit_code}")
        items.append(
            {
                "path": str(file_path),
                "exit_code": exit_code,
                **render_verification_json(report),
            }
        )
        exit_codes.append(exit_code)
    overall_exit_code = aggregate_exit_codes(exit_codes)
    if output_format == "json":
        counts = {
            "files": len(items),
            "passed": sum(1 for item in items if item["status"] == "PASS"),
            "warnings": sum(1 for item in items if item["status"] == "WARNING"),
            "failed": sum(1 for item in items if item["status"] == "FAIL"),
        }
        _print_json_envelope(
            command="verify-batch",
            exit_code=overall_exit_code,
            subject=_subject_for_path(path, file_count=len(items)),
            payload={"results": items, "counts": counts},
            stable_output=stable_output,
        )
    raise typer.Exit(overall_exit_code)


@app.command("diff")
def diff_command(
    old: Path = typer.Argument(..., help="Baseline receipt."),
    new: Path = typer.Argument(..., help="Candidate receipt."),
) -> None:
    differences = diff_receipts(old, new)
    if not differences:
        console.print("No payload differences.")
        raise typer.Exit(0)
    for path, previous, current in differences:
        console.print(f"{path}: {previous!r} -> {current!r}")
    raise typer.Exit(1)


def run(argv: list[str] | None = None, *, prog_name: str = "inkreceipts", deprecated_cli: bool = False) -> int:
    argv = list(argv or [])
    if deprecated_cli:
        warnings.warn(
            "The 'bankabil' CLI is deprecated and will be removed in a future major release. Use 'inkreceipts' instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        print("DEPRECATION: 'bankabil' is a compatibility shim. Use 'inkreceipts' instead.", file=sys.stderr)
    if "--version" in argv:
        print(f"{prog_name} {__version__}")
        return 0
    try:
        app(args=argv, prog_name=prog_name, standalone_mode=True)
        return 0
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 0
    except typer.BadParameter as exc:
        print(f"{prog_name}: {exc}", file=sys.stderr)
        return int(ExitCode.USAGE)
    except Exception as exc:
        print(f"{prog_name} error: {exc}", file=sys.stderr)
        return int(ExitCode.INTERNAL)


def main() -> None:
    raise SystemExit(run(sys.argv[1:]))
