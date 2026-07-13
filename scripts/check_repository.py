from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MINIMUM_PYTHON = tuple(int(part) for part in "3.11".split("."))


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise RuntimeError(f"required tool {name!r} is not available on PATH")
    return path


def preflight() -> None:
    if sys.version_info < MINIMUM_PYTHON:
        raise RuntimeError("python 3.11+ is required for repository validation")
    require_tool("cargo")
    require_tool("node")
    require_tool("npm")


def run_step(name: str, command: list[str], *, cwd: Path = ROOT) -> None:
    print(f"[check] {name}: {' '.join(command)}")
    subprocess.run(command, cwd=cwd, check=True)


def main() -> int:
    try:
        preflight()
        run_step("ruff", [sys.executable, "-m", "ruff", "check", "."])
        run_step("mypy", [sys.executable, "-m", "mypy", "src"])
        run_step("core dependency boundary", [sys.executable, "scripts/check_core_dependencies.py"])
        run_step("cargo test core", ["cargo", "test", "-p", "inkreceipts-core"])
        run_step("cargo test host", ["cargo", "test", "-p", "inkreceipts-host"])
        run_step("cargo check py bridge", ["cargo", "check", "-p", "inkreceipts-py"])
        run_step("pytest", [sys.executable, "-m", "pytest", "-q"])
        run_step("generated artifacts", [sys.executable, "scripts/generate_docs_artifacts.py", "--check"])
        run_step("python package build", [sys.executable, "-m", "build"])
        dist_paths = sorted(Path("dist").glob("*"))
        run_step("twine check", [sys.executable, "-m", "twine", "check", *[str(path) for path in dist_paths]])
        run_step("npm ci", ["npm", "ci"])
        run_step("site lint", ["npm", "run", "lint"])
        run_step("site typecheck", ["npm", "run", "typecheck"])
        run_step("site content validation", ["npm", "run", "validate:content"])
        run_step("generated site data drift", ["npm", "run", "generate:data", "--", "--check"])
        run_step("site tests", ["npm", "run", "test:site"])
        run_step("typescript conformance", ["npm", "run", "conformance"])
    except RuntimeError as exc:
        print(f"[check] preflight: {exc}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as exc:
        return exc.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
