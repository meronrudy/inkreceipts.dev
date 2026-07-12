from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import typer
from rich.console import Console

from . import __version__
from .api import diff as diff_receipts
from .api import doctor, issue, replay, validate, verify, verify_batch, verify_chain
from .constants import DEVELOPMENT_KEY_LABEL
from .crypto import EnvironmentSigner, EphemeralSigner, FileSigner, default_key_path, ensure_key_record, load_key_record
from .demo import demo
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
from .utils import json_dumps, parse_cli_value, parse_json_input, set_path_value

app = typer.Typer(add_completion=False, help="Ink Receipts: signed, portable underwriting decision receipts.")
key_app = typer.Typer(help="Manage local signing keys.")
app.add_typer(key_app, name="key")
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


def _exit_for_status(status: VerificationStatus) -> None:
    raise typer.Exit(0 if status == VerificationStatus.PASS else 1)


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
    _exit_for_status(result.report.status)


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
    _exit_for_status(report.status)


@app.command("verify")
def verify_command(
    path: str = typer.Argument(..., help="Receipt path or inline JSON."),
    output_format: str = typer.Option("text", "--format", help="Verification output format: text or json."),
    stable_output: bool = typer.Option(False, "--stable-output", hidden=True),
) -> None:
    if output_format not in {"text", "json"}:
        raise typer.BadParameter("format must be 'text' or 'json'")
    try:
        report = verify(path)
    except (FileNotFoundError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    if output_format == "json":
        console.print(json_dumps(render_verification_json(report)))
    else:
        console.print(render_verification(report, context=RenderContext(stable=stable_output)))
    _exit_for_status(report.status)


@app.command("verify-chain")
def verify_chain_command(path: Path = typer.Argument(..., help="Chain JSON file or directory of receipts.")) -> None:
    report = verify_chain(path)
    console.print(render_chain_verification(report))
    _exit_for_status(report.status)


@app.command("explain")
def explain_command(path: str = typer.Argument(..., help="Receipt path or inline JSON.")) -> None:
    console.print(explain_report(verify(path)))


@app.command("replay")
def replay_command(path: str = typer.Argument(..., help="Receipt path or inline JSON.")) -> None:
    console.print(replay(path))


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
def doctor_command(stable_output: bool = typer.Option(False, "--stable-output", hidden=True)) -> None:
    context = RenderContext(stable=stable_output)
    report = doctor(context=context)
    console.print(render_verification(report, context=context))
    for finding in report.findings:
        console.print(f"- {finding.code}: {finding.message}")
    _exit_for_status(report.status)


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
def validate_command(path: Path = typer.Argument(..., help="Receipt file or directory.")) -> None:
    results = validate(path)
    failed = False
    for file_path, ok, detail in results:
        status = "PASS" if ok else "FAIL"
        console.print(f"{status} {file_path} {detail}")
        failed = failed or not ok
    raise typer.Exit(1 if failed else 0)


@app.command("verify-batch")
def verify_batch_command(path: Path = typer.Argument(..., help="Receipt file or directory.")) -> None:
    reports = verify_batch(path)
    failed = False
    for file_path, report in reports:
        console.print(f"{report.status.value} {file_path}")
        failed = failed or report.status != VerificationStatus.PASS
    raise typer.Exit(1 if failed else 0)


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
        return 2
    except Exception as exc:
        print(f"{prog_name} error: {exc}", file=sys.stderr)
        return 10


def main() -> None:
    raise SystemExit(run(sys.argv[1:]))
