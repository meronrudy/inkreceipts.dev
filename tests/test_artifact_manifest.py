from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "data" / "generated" / "artifact-manifest.json"
TRACKED_DIRECTORIES = [
    ROOT / "public" / "generated",
    ROOT / "data" / "generated",
    ROOT / "test_vectors",
    ROOT / "schemas",
]
KNOWN_CLASSES = {"normative", "stable-rendered", "runtime-diagnostic"}


def _tracked_files() -> set[str]:
    files: set[str] = set()
    for directory in TRACKED_DIRECTORIES:
        if not directory.exists():
            continue
        files.update(str(path.relative_to(ROOT)) for path in directory.rglob("*") if path.is_file())
    return files


def test_artifact_manifest_covers_generated_directories() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    entries = manifest["artifacts"]
    manifest_paths = {entry["path"] for entry in entries}
    tracked_files = _tracked_files()

    assert tracked_files == manifest_paths, {
        "missing_from_manifest": sorted(tracked_files - manifest_paths),
        "missing_from_repository": sorted(manifest_paths - tracked_files),
    }


def test_artifact_manifest_entries_are_valid() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    for entry in manifest["artifacts"]:
        assert entry["class"] in KNOWN_CLASSES, entry["path"]
        assert (ROOT / entry["generator"]).exists(), entry["generator"]
        assert isinstance(entry["source_inputs"], list), entry["path"]
        assert isinstance(entry["normalizers"], list), entry["path"]
        if entry["class"] == "runtime-diagnostic":
            assert not entry["required_in_git"], entry["path"]
            assert not entry["byte_identical_across_platforms"], entry["path"]
