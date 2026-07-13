from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import pwd
import site
import subprocess
import tempfile
from pathlib import Path

_NATIVE = None
ROOT = Path(__file__).resolve().parents[2]


def _candidate_paths() -> list[Path]:
    package_dir = Path(__file__).resolve().parent
    candidates: list[Path] = []
    for suffix in importlib.machinery.EXTENSION_SUFFIXES:
        candidates.extend(package_dir.glob(f"_inkcore*{suffix}"))
    for base in [*site.getsitepackages(), site.getusersitepackages()]:
        target = Path(base) / "inkreceipts"
        if not target.exists():
            continue
        for suffix in importlib.machinery.EXTENSION_SUFFIXES:
            candidates.extend(target.glob(f"_inkcore*{suffix}"))
    unique: list[Path] = []
    for candidate in candidates:
        if candidate not in unique:
            unique.append(candidate)
    return unique


def _load_native():
    global _NATIVE
    if _NATIVE is not None:
        return _NATIVE
    for candidate in _candidate_paths():
        spec = importlib.util.spec_from_file_location("_inkcore", candidate)
        if spec is None or spec.loader is None:
            continue
        try:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        except Exception:
            continue
        _NATIVE = module
        return module
    return None


def _host_base_command() -> list[str]:
    configured = os.environ.get("INKRECEIPTS_HOST_BIN")
    if configured:
        return [configured]
    built = ROOT / "target" / "debug" / "inkreceipts-host"
    if built.exists():
        return [str(built)]
    return ["cargo", "run", "--quiet", "-p", "inkreceipts-host", "--bin", "inkreceipts-host", "--"]


def _host_env() -> dict[str, str]:
    env = dict(os.environ)
    real_home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    env.setdefault("RUSTUP_HOME", str(real_home / ".rustup"))
    env.setdefault("CARGO_HOME", str(real_home / ".cargo"))
    return env


def _run_host(*args: str, input_text: str | None = None) -> str:
    result = subprocess.run(
        [*_host_base_command(), *args],
        cwd=ROOT,
        env=_host_env(),
        input=input_text,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "rust host command failed"
        raise RuntimeError(message)
    return result.stdout


def _with_temp_json(value: str, callback):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=True, encoding="utf-8") as handle:
        handle.write(value)
        handle.flush()
        return callback(handle.name)


def demo(out_dir: str | None = None) -> str:
    native = _load_native()
    if native is not None and hasattr(native, "demo"):
        return native.demo(out_dir)
    args = ["demo"]
    if out_dir:
        args.extend(["--out", out_dir])
    return _run_host(*args)


def gate(request_json: str, out_dir: str | None = None) -> str:
    native = _load_native()
    if native is not None and hasattr(native, "gate"):
        return native.gate(request_json, out_dir)

    def _invoke(path: str) -> str:
        args = ["gate", path]
        if out_dir:
            args.extend(["--out", out_dir])
        return _run_host(*args)

    return _with_temp_json(request_json, _invoke)


def verify(receipt_json: str) -> str:
    native = _load_native()
    if native is not None and hasattr(native, "verify"):
        return native.verify(receipt_json)
    return _with_temp_json(receipt_json, lambda path: _run_host("verify", path))


def compare(left_receipt_json: str, right_receipt_json: str) -> str:
    native = _load_native()
    if native is not None and hasattr(native, "compare"):
        return native.compare(left_receipt_json, right_receipt_json)

    def _with_right(left_path: str) -> str:
        return _with_temp_json(right_receipt_json, lambda right_path: _run_host("compare", left_path, right_path))

    return _with_temp_json(left_receipt_json, _with_right)


def doctor() -> str:
    native = _load_native()
    if native is not None and hasattr(native, "doctor"):
        return native.doctor()
    return _run_host("doctor")


__all__ = ["compare", "demo", "doctor", "gate", "verify"]
