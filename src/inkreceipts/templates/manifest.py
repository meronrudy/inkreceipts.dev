from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib


@dataclass(frozen=True)
@dataclass(frozen=True)
class ProofConfig:
    pass_fixture: str
    tamper_path: str
    tamper_value: str

@dataclass(frozen=True)
class TemplateManifest:
    id: str
    name: str
    version: str
    core_version_range: str
    receipt_profiles: tuple[str, ...]
    description: str
    alpha: bool
    scaffold_version: str
    manifest_path: Path
    template_root: Path
    scaffold_dir: Path
    profiles_dir: Path
    fixtures_dir: Path
    generators_dir: Path
    exports_dir: Path
    template_module_path: Path
    proof: ProofConfig | None = None


def load_template_manifest(manifest_path: str | Path) -> TemplateManifest:
    resolved = Path(manifest_path).resolve()
    root = resolved.parent
    data = tomllib.loads(resolved.read_text(encoding="utf-8"))
    paths = data.get("paths", {})
    return TemplateManifest(
        id=data["id"],
        name=data["name"],
        version=data["version"],
        core_version_range=data["core_version_range"],
        receipt_profiles=tuple(data.get("profiles", [])),
        description=data.get("description", ""),
        alpha=bool(data.get("alpha", True)),
        scaffold_version=data.get("scaffold_version", data["version"]),
        manifest_path=resolved,
        template_root=root,
        scaffold_dir=root / paths.get("scaffold", "scaffold"),
        profiles_dir=root / paths.get("profiles", "profiles"),
        fixtures_dir=root / paths.get("fixtures", "fixtures"),
        generators_dir=root / paths.get("generators", "generators"),
        exports_dir=root / paths.get("exports", "exports"),
        template_module_path=root / paths.get("template_module", "template.py"),
    )


__all__ = ["TemplateManifest", "load_template_manifest"]
