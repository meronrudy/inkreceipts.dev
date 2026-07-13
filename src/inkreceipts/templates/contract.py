from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Protocol, runtime_checkable

from .manifest import TemplateManifest


class Generator(Protocol):
    id: str

    def generate(self, options: Mapping[str, str]) -> object:
        ...


class TemplateFixtures(Protocol):
    def categories(self) -> Mapping[str, tuple[Path, ...]]:
        ...


class ReceiptProfile(Protocol):
    id: str
    template_id: str

    def validate_receipt(self, receipt: object) -> list[object]:
        ...


class InstitutionalExport(Protocol):
    id: str

    def render(self, receipt: object) -> str:
        ...


class TemplateUpgrade(Protocol):
    id: str
    description: str

    def apply(self, project_dir: Path) -> None:
        ...


@runtime_checkable
class InkTemplate(Protocol):
    id: str
    name: str
    receipt_profile: str
    core_version_range: str

    def manifest(self) -> TemplateManifest:
        ...

    def scaffold(self, project_dir: Path, options: Mapping[str, str]) -> None:
        ...

    def generators(self) -> Mapping[str, Generator]:
        ...

    def fixtures(self) -> TemplateFixtures:
        ...

    def profiles(self) -> Iterable[ReceiptProfile]:
        ...

    def institutional_exports(self) -> Mapping[str, InstitutionalExport]:
        ...

    def upgrade_steps(self, from_version: str, to_version: str) -> Iterable[TemplateUpgrade]:
        ...


__all__ = [
    "Generator",
    "InkTemplate",
    "InstitutionalExport",
    "ReceiptProfile",
    "TemplateFixtures",
    "TemplateUpgrade",
    "TemplateManifest",
]
