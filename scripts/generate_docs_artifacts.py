from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import site
import subprocess
import sys
import tempfile
from pathlib import Path
try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PUBLIC_GENERATED = ROOT / "public" / "generated"
DATA_GENERATED = ROOT / "data" / "generated"
SCHEMAS = ROOT / "schemas"
HIDDEN_PYTHON_EXPORTS = {"AWSKMSSigner", "AzureKeyVaultSigner", "GoogleCloudKMSSigner", "PKCS11Signer"}
CLI_BOOTSTRAP = (
    "import pathlib, sys; "
    f"sys.path.insert(0, {str(SRC)!r}); "
    "from inkreceipts.cli import run; "
    "raise SystemExit(run(sys.argv[1:]))"
)


def _import_sdk():
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    import inkreceipts  # type: ignore

    return inkreceipts


def _normalize_output(text: str, workdir: Path) -> str:
    normalized = text.replace(str(workdir), "<tmp>")
    normalized = re.sub(r"ir_\d{14}_[a-z0-9]+", "ir_<receipt_id>", normalized)
    normalized = re.sub(r"ink:key:[^\s]+", "ink:key:<development>", normalized)
    return normalized


def _pythonpath_entries() -> str:
    entries = [str(SRC)]
    for candidate in [*site.getsitepackages(), site.getusersitepackages(), os.environ.get("PYTHONPATH", "")]:
        if not candidate:
            continue
        if os.pathsep in candidate:
            entries.extend(part for part in candidate.split(os.pathsep) if part)
        else:
            entries.append(candidate)
    seen: list[str] = []
    for entry in entries:
        if entry not in seen:
            seen.append(entry)
    return os.pathsep.join(seen)


def _subprocess_env(workdir: Path, extra_env: dict[str, str] | None = None) -> dict[str, str]:
    env = {
        **os.environ,
        "PYTHONPATH": _pythonpath_entries(),
        "HOME": str(workdir),
        "USERPROFILE": str(workdir),
        "NO_COLOR": "1",
        "PYTHONNOUSERSITE": "1",
    }
    if extra_env:
        env.update(extra_env)
    return env


def _run_cli(*args: str, expect: int | None = 0, cwd: Path | None = None, extra_env: dict[str, str] | None = None) -> str:
    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = cwd or Path(tmpdir)
        env = _subprocess_env(workdir, extra_env)
        result = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, *args],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        output = _normalize_output((result.stdout + result.stderr).strip(), workdir)
        if expect is not None and result.returncode != expect:
            raise RuntimeError(f"command {' '.join(args)} returned {result.returncode}, expected {expect}\n{output}")
        return output + ("\n" if output else "")


def _capture_runtime_artifacts() -> dict[str, str]:
    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = Path(tmpdir)
        env = _subprocess_env(workdir)

        demo = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "demo", "underwriting", "--out", str(workdir / "receipts")],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if demo.returncode != 0:
            raise RuntimeError(demo.stdout + demo.stderr)

        receipt = workdir / "receipts" / "underwriting-quote.json"
        verify_pass = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "verify", str(receipt)],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if verify_pass.returncode != 0:
            raise RuntimeError(verify_pass.stdout + verify_pass.stderr)

        tamper = subprocess.run(
            [
                sys.executable,
                "-c",
                CLI_BOOTSTRAP,
                "tamper",
                str(receipt),
                "--set",
                "outcome.premium=12000.00",
            ],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if tamper.returncode != 0:
            raise RuntimeError(tamper.stdout + tamper.stderr)

        tampered = workdir / "receipts" / "underwriting-quote-tampered.json"
        verify_fail = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "verify", str(tampered)],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if verify_fail.returncode == 0:
            raise RuntimeError("tampered verification unexpectedly passed")

        doctor = subprocess.run(
            [sys.executable, "-c", CLI_BOOTSTRAP, "doctor"],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
        )
        if doctor.returncode != 0:
            raise RuntimeError(doctor.stdout + doctor.stderr)

        return {
            "demo-output.txt": _normalize_output(demo.stdout, workdir),
            "verify-pass.txt": _normalize_output(verify_pass.stdout, workdir),
            "verify-fail.txt": _normalize_output(verify_fail.stdout, workdir),
            "doctor-output.txt": _normalize_output(doctor.stdout, workdir),
        }


def _public_python_api(ink) -> dict:
    exports = sorted(item for item in getattr(ink, "__all__", []) if item not in HIDDEN_PYTHON_EXPORTS)
    return {
        "version": ink.__version__,
        "exports": exports,
    }


def _public_enums(ink) -> dict[str, list[str]]:
    from inkreceipts.models import EvidenceDisclosure, FindingSeverity, RevocationStatus  # type: ignore

    return {
        "actions": [item.value for item in ink.Action],
        "control_statuses": [item.value for item in ink.ControlStatus],
        "review_statuses": [item.value for item in ink.ReviewStatus],
        "trust_levels": [item.value for item in ink.TrustLevel],
        "verification_statuses": [item.value for item in ink.VerificationStatus],
        "signer_identity_statuses": [item.value for item in ink.SignerIdentityStatus],
        "institutional_trust_statuses": [item.value for item in ink.InstitutionalTrustStatus],
        "revocation_statuses": [item.value for item in RevocationStatus],
        "evidence_disclosure_levels": [item.value for item in EvidenceDisclosure],
        "finding_severities": [item.value for item in FindingSeverity],
    }


def _runtime_artifact_manifest(cli_help: str, runtime_outputs: dict[str, str]) -> dict[str, str]:
    revision = "working-tree"
    try:
        revision = (
            subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=True,
            )
            .stdout.strip()
            or revision
        )
    except Exception:
        pass

    return {
        "generated_at": revision,
        "cli_help": cli_help,
        "demo_command": "python3 -m inkreceipts demo underwriting --out receipts",
        "demo_output": runtime_outputs["demo-output.txt"],
        "verify_pass": runtime_outputs["verify-pass.txt"],
        "verify_fail": runtime_outputs["verify-fail.txt"],
        "doctor_output": runtime_outputs["doctor-output.txt"],
    }


def _finding_codes() -> dict[str, list[str]]:
    codes: dict[str, list[str]] = {}
    pattern = re.compile(r'code="([^"]+)"')
    for path in sorted((SRC / "inkreceipts").rglob("*.py")):
        found = sorted(set(pattern.findall(path.read_text(encoding="utf-8"))))
        if found:
            codes[str(path.relative_to(ROOT))] = found
    return codes


def _version_matrix() -> dict:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = pyproject["project"]
    classifiers = [item for item in project.get("classifiers", []) if item.startswith("Programming Language :: Python :: 3.")]
    return {
        "package": project["name"],
        "version": project["version"],
        "requires_python": project["requires-python"],
        "supported_python": [item.rsplit("::", 1)[-1].strip() for item in classifiers],
    }


def _render() -> dict[Path, str]:
    ink = _import_sdk()
    PUBLIC_GENERATED.mkdir(parents=True, exist_ok=True)
    DATA_GENERATED.mkdir(parents=True, exist_ok=True)
    SCHEMAS.mkdir(parents=True, exist_ok=True)

    artifacts: dict[Path, str] = {}
    cli_help = _run_cli("--help")
    artifacts[PUBLIC_GENERATED / "cli-help.txt"] = cli_help
    runtime_outputs = _capture_runtime_artifacts()
    for name, content in runtime_outputs.items():
        artifacts[PUBLIC_GENERATED / name] = content
    receipt_schema = json.dumps(ink.receipt_schema(), indent=2, sort_keys=True) + "\n"
    underwriting_profile_schema = json.dumps(ink.underwriting_profile_schema(), indent=2, sort_keys=True) + "\n"
    artifacts[PUBLIC_GENERATED / "receipt-v0.1.json"] = receipt_schema
    artifacts[PUBLIC_GENERATED / "underwriting-profile-v0.1.json"] = underwriting_profile_schema
    artifacts[SCHEMAS / "receipt-v0.1.json"] = receipt_schema
    artifacts[SCHEMAS / "underwriting-profile-v0.1.json"] = underwriting_profile_schema
    artifacts[DATA_GENERATED / "python-api.json"] = json.dumps(_public_python_api(ink), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "finding-codes.json"] = json.dumps(_finding_codes(), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "version-matrix.json"] = json.dumps(_version_matrix(), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "public-enums.json"] = json.dumps(_public_enums(ink), indent=2, sort_keys=True) + "\n"
    artifacts[DATA_GENERATED / "runtime-artifacts.json"] = json.dumps(
        _runtime_artifact_manifest(cli_help, runtime_outputs),
        indent=2,
        sort_keys=True,
    ) + "\n"
    return artifacts


def _check(artifacts: dict[Path, str]) -> int:
    mismatches: list[str] = []
    for path, content in artifacts.items():
        if not path.exists():
            mismatches.append(f"missing generated artifact: {path}")
            continue
        current = path.read_text(encoding="utf-8")
        if current != content:
            diff = "".join(
                difflib.unified_diff(
                    current.splitlines(True),
                    content.splitlines(True),
                    fromfile=f"{path} (current)",
                    tofile=f"{path} (new)",
                    n=1,
                )
            )
            mismatches.append(f"generated artifact drift: {path}\n{diff[:2000]}")
    if mismatches:
        print("\n".join(mismatches), file=sys.stderr)
        return 1
    print("generated artifacts: PASS")
    return 0


def _write(artifacts: dict[Path, str]) -> int:
    for path, content in artifacts.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print("generated artifacts: updated")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate proof-carrying documentation artifacts.")
    parser.add_argument("--check", action="store_true", help="Check current generated artifacts for drift.")
    args = parser.parse_args()
    artifacts = _render()
    return _check(artifacts) if args.check else _write(artifacts)


if __name__ == "__main__":
    raise SystemExit(main())
