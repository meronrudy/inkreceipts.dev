from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_step(name: str, command: list[str], *, cwd: Path = ROOT) -> None:
    print(f"[check] {name}: {' '.join(command)}")
    subprocess.run(command, cwd=cwd, check=True)


def main() -> int:
    try:
        run_step("ruff", [sys.executable, "-m", "ruff", "check", "."])
        run_step("mypy", [sys.executable, "-m", "mypy", "src"])
        run_step("pytest", [sys.executable, "-m", "pytest", "-q"])
        run_step("generated artifacts", [sys.executable, "scripts/generate_docs_artifacts.py", "--check"])
        run_step("python package build", [sys.executable, "-m", "build"])
        dist_paths = sorted(Path("dist").glob("*"))
        run_step("twine check", [sys.executable, "-m", "twine", "check", *[str(path) for path in dist_paths]])
    except subprocess.CalledProcessError as exc:
        return exc.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
