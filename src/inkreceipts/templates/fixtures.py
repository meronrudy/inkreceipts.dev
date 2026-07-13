from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ..core.exit_codes import FailPolicy, resolve_report_exit_code
from ..verification import verify_path

FIXTURE_CATEGORIES = ("pass", "warning", "fail", "tamper")


@dataclass(frozen=True)
class FilesystemTemplateFixtures:
    root: Path

    def categories(self) -> Mapping[str, tuple[Path, ...]]:
        return {
            category: tuple(sorted((self.root / category).glob("*.json"))) if (self.root / category).exists() else ()
            for category in FIXTURE_CATEGORIES
        }


@dataclass(frozen=True)
class FixtureResult:
    category: str
    path: Path
    exit_code: int
    status: str


def run_fixture_suite(fixtures: FilesystemTemplateFixtures, *, fail_policy: FailPolicy = FailPolicy.DEFAULT) -> list[FixtureResult]:
    results: list[FixtureResult] = []
    for category, files in fixtures.categories().items():
        for path in files:
            report = verify_path(path)
            results.append(
                FixtureResult(
                    category=category,
                    path=path,
                    exit_code=resolve_report_exit_code(report, fail_policy=fail_policy),
                    status=report.status.value,
                )
            )
    return results


__all__ = ["FIXTURE_CATEGORIES", "FilesystemTemplateFixtures", "FixtureResult", "run_fixture_suite"]
