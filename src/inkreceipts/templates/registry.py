from __future__ import annotations

import importlib.util
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from ..models import Finding, FindingSeverity, InkReceipt, VerificationStatus
from .contract import Generator, InkTemplate, InstitutionalExport, ReceiptProfile, TemplateUpgrade
from .exports import MarkdownExport
from .fixtures import FilesystemTemplateFixtures
from .generators import CallableGenerator
from .manifest import TemplateManifest, load_template_manifest
from .upgrades import NoopTemplateUpgrade


@dataclass(frozen=True)
class FilesystemReceiptProfile:
    id: str
    template_id: str
    path: Path
    required_fields: tuple[str, ...]

    def validate_receipt(self, receipt: InkReceipt) -> list[Finding]:
        findings: list[Finding] = []
        receipt_json = receipt.to_json()
        for field_name in self.required_fields:
            if field_name not in receipt_json or receipt_json[field_name] in (None, [], {}):
                findings.append(
                    Finding(
                        severity=FindingSeverity.FAIL,
                        code="MISSING_REQUIRED_FIELD",
                        message=f"Receipt profile requires field {field_name!r}.",
                        path=field_name,
                    )
                )
        if not findings:
            findings.append(
                Finding(
                    severity=FindingSeverity.PASS,
                    code="PROFILE_VALIDATED",
                    message=f"Receipt satisfies the {self.id} profile shape.",
                )
            )
        return findings


class FilesystemInkTemplate:
    def __init__(self, manifest: TemplateManifest):
        self._manifest = manifest
        self.id = manifest.id
        self.name = manifest.name
        self.receipt_profile = manifest.receipt_profiles[0]
        self.core_version_range = manifest.core_version_range

    def manifest(self) -> TemplateManifest:
        return self._manifest

    def scaffold(self, project_dir: Path, options: Mapping[str, str]) -> None:
        project_dir.mkdir(parents=True, exist_ok=True)
        source_root = self._manifest.scaffold_dir
        if source_root.exists():
            for source in source_root.rglob("*"):
                relative = source.relative_to(source_root)
                destination = project_dir / relative
                if source.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
                    continue
                rendered = source.read_text(encoding="utf-8")
                for key, value in options.items():
                    rendered = rendered.replace(f"{{{{ {key} }}}}", value)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(rendered, encoding="utf-8")

    def generators(self) -> Mapping[str, Generator]:
        return cast(Mapping[str, Generator], _load_generators(self._manifest))

    def fixtures(self) -> FilesystemTemplateFixtures:
        return FilesystemTemplateFixtures(self._manifest.fixtures_dir)

    def profiles(self) -> Iterable[ReceiptProfile]:
        return cast(Iterable[ReceiptProfile], _load_profiles(self._manifest))

    def institutional_exports(self) -> Mapping[str, InstitutionalExport]:
        return cast(Mapping[str, InstitutionalExport], _load_exports(self._manifest))

    def upgrade_steps(self, from_version: str, to_version: str) -> Iterable[TemplateUpgrade]:
        if from_version == to_version:
            return [
                cast(
                    TemplateUpgrade,
                    NoopTemplateUpgrade(
                        id=f"{self.id}-noop",
                        description=f"No upgrade is required for template {self.id} at version {to_version}.",
                    ),
                ),
            ]
        return [
            cast(
                TemplateUpgrade,
                NoopTemplateUpgrade(
                    id=f"{self.id}-diagnostic",
                    description=f"Template {self.id} has no migration steps for {from_version} -> {to_version} in v0.6.0-alpha.",
                ),
            ),
        ]


def _module_from_path(path: Path, *, module_name: str) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"unable to load template module at {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_generators(manifest: TemplateManifest) -> dict[str, CallableGenerator]:
    generators: dict[str, CallableGenerator] = {}
    for path in sorted(manifest.generators_dir.glob("*.py")):
        module = _module_from_path(path, module_name=f"inkreceipts_template_generator_{manifest.id}_{path.stem}")
        generators[path.stem.replace("_", "-")] = CallableGenerator(
            id=path.stem.replace("_", "-"),
            generate_fn=module.generate,
        )
    return generators


def _load_profiles(manifest: TemplateManifest) -> list[FilesystemReceiptProfile]:
    profiles: list[FilesystemReceiptProfile] = []
    for path in sorted(manifest.profiles_dir.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        fields = tuple(key for key in payload.keys() if key not in {"profile"})
        profiles.append(
            FilesystemReceiptProfile(
                id=payload["profile"],
                template_id=manifest.id,
                path=path,
                required_fields=fields,
            )
        )
    return profiles


def _load_exports(manifest: TemplateManifest) -> dict[str, MarkdownExport]:
    exports: dict[str, MarkdownExport] = {}
    for path in sorted(manifest.exports_dir.glob("*.py")):
        module = _module_from_path(path, module_name=f"inkreceipts_template_export_{manifest.id}_{path.stem}")
        exports[path.stem.replace("_", "-")] = MarkdownExport(
            id=path.stem.replace("_", "-"),
            render_fn=module.render,
        )
    return exports


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def source_templates_root() -> Path:
    return _repo_root() / "templates"


def bundled_templates_root() -> Path:
    return Path(__file__).resolve().parents[1] / "_bundled_templates"


def available_template_roots() -> tuple[Path, ...]:
    roots: list[Path] = []
    source_root = source_templates_root()
    bundled_root = bundled_templates_root()
    if source_root.exists():
        roots.append(source_root)
    if bundled_root.exists():
        roots.append(bundled_root)
    return tuple(roots)


def load_template_registry() -> dict[str, InkTemplate]:
    registry: dict[str, InkTemplate] = {}
    for root in available_template_roots():
        for manifest_path in sorted(root.glob("*/manifest.toml")):
            manifest = load_template_manifest(manifest_path)
            registry.setdefault(manifest.id, FilesystemInkTemplate(manifest))
    return registry


def get_template(template_id: str) -> InkTemplate:
    registry = load_template_registry()
    if template_id not in registry:
        raise KeyError(template_id)
    return registry[template_id]


def find_template_for_profile(profile: str) -> InkTemplate | None:
    for template in load_template_registry().values():
        if profile in template.manifest().receipt_profiles:
            return template
    return None


def list_template_manifests() -> list[TemplateManifest]:
    return [template.manifest() for template in load_template_registry().values()]


def supported_template_profiles() -> dict[str, str]:
    return {
        profile: manifest.id
        for manifest in list_template_manifests()
        for profile in manifest.receipt_profiles
    }


def template_doctor(template_id: str | None = None) -> dict[str, Any]:
    templates = load_template_registry()
    items = [templates[template_id]] if template_id is not None else list(templates.values())
    reports: list[dict[str, Any]] = []
    for template in items:
        manifest = template.manifest()
        fixtures = template.fixtures().categories()
        reports.append(
            {
                "id": manifest.id,
                "name": manifest.name,
                "manifest_valid": True,
                "scaffold_exists": manifest.scaffold_dir.exists(),
                "bundled_source_sync": _sync_state(manifest.id),
                "generator_ids": sorted(template.generators()),
                "export_ids": sorted(template.institutional_exports()),
                "profiles": [profile.id for profile in template.profiles()],
                "fixture_counts": {category: len(paths) for category, paths in fixtures.items()},
            }
        )
    return {"templates": reports}


def _sync_state(template_id: str) -> str:
    source = source_templates_root() / template_id
    bundled = bundled_templates_root() / template_id
    if not source.exists():
        return "bundled-only"
    if not bundled.exists():
        return "missing-bundled-copy"
    source_files = sorted(path.relative_to(source) for path in source.rglob("*") if path.is_file())
    bundled_files = sorted(path.relative_to(bundled) for path in bundled.rglob("*") if path.is_file())
    if source_files != bundled_files:
        return "file-set-drift"
    for relative in source_files:
        if (source / relative).read_bytes() != (bundled / relative).read_bytes():
            return "content-drift"
    return "in-sync"


def validate_profile_semantics(receipt: InkReceipt) -> tuple[VerificationStatus, str | None, list[Finding], str | None]:
    template = find_template_for_profile(receipt.profile)
    if template is None:
        return VerificationStatus.UNAVAILABLE, None, [], None
    profile = next(profile for profile in template.profiles() if profile.id == receipt.profile)
    findings = cast(list[Finding], profile.validate_receipt(receipt))
    status = VerificationStatus.FAIL if any(finding.severity == FindingSeverity.FAIL for finding in findings) else VerificationStatus.PASS
    return status, template.id, findings, profile.id


__all__ = [
    "FilesystemInkTemplate",
    "FilesystemReceiptProfile",
    "available_template_roots",
    "bundled_templates_root",
    "find_template_for_profile",
    "get_template",
    "list_template_manifests",
    "load_template_registry",
    "source_templates_root",
    "supported_template_profiles",
    "template_doctor",
    "validate_profile_semantics",
]
