from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

ALLOWED_STATUSES = {"NORMATIVE", "VERIFIED", "ILLUSTRATIVE", "EXPERIMENTAL", "HISTORICAL"}
REQUIRED_FRONTMATTER = {
    "title",
    "document_type",
    "status",
    "owner",
    "applies_to",
    "profile",
    "last_verified_commit",
    "last_verified_date",
    "related_tests",
    "related_examples",
    "related_specs",
}
REQUIRED_SECTIONS = [
    "Capability",
    "Trust context",
    "Prerequisites",
    "Minimal path",
    "Expected artifact",
    "Verify",
    "Expected verification",
    "Failure demonstration",
    "What this establishes",
    "What this does not establish",
    "Production considerations",
    "Related specifications",
    "Integrity metadata",
]
ADR_SECTIONS = [
    "Status",
    "Context",
    "Decision",
    "Alternatives considered",
    "Consequences",
    "Evidence",
    "Review trigger",
]
PROHIBITED_PATTERNS = [
    re.compile(r"\benterprise-grade trust\b", re.IGNORECASE),
    re.compile(r"\binsurance-grade\b", re.IGNORECASE),
    re.compile(r"\bmilitary-grade encryption\b", re.IGNORECASE),
    re.compile(r"\btamper-proof\b", re.IGNORECASE),
    re.compile(r"\bactuarially validated\b", re.IGNORECASE),
    re.compile(r"\bverified identity\b", re.IGNORECASE),
    re.compile(r"\bauthentic and unaltered\b", re.IGNORECASE),
]


def _frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("missing YAML front matter")
    try:
        _, raw, body = text.split("---\n", 2)
    except ValueError as exc:
        raise ValueError("invalid front matter block") from exc
    data = yaml.safe_load(raw) or {}
    return data, body


def _strip_code_fences(body: str) -> str:
    parts = body.split("```")
    return "".join(parts[::2])


def _canonical_pages() -> list[Path]:
    pages = [ROOT / "README.md", ROOT / "docs" / "index.md"]
    pages.extend(path for path in (ROOT / "docs").rglob("*.md") if "decisions" not in path.parts)
    pages.extend(path for path in (ROOT / "examples").glob("*/README.md"))
    unique = []
    seen = set()
    for page in pages:
        if page.exists() and page not in seen:
            unique.append(page)
            seen.add(page)
    return unique


def _adr_pages() -> list[Path]:
    return sorted(path for path in (ROOT / "docs" / "decisions").glob("*.md") if path.name[:4].isdigit())


def _check_frontmatter(path: Path, data: dict, errors: list[str]) -> None:
    missing = [key for key in REQUIRED_FRONTMATTER if key not in data]
    if missing:
        errors.append(f"{path}: missing front matter keys: {', '.join(missing)}")
    applies_to = data.get("applies_to", {})
    if not isinstance(applies_to, dict) or not applies_to.get("package") or not applies_to.get("version"):
        errors.append(f"{path}: applies_to.package and applies_to.version are required")
    status = data.get("status")
    if status not in ALLOWED_STATUSES:
        errors.append(f"{path}: invalid status {status!r}")


def _check_sections(path: Path, body: str, sections: list[str], errors: list[str]) -> None:
    for section in sections:
        if f"## {section}" not in body:
            errors.append(f"{path}: missing section '## {section}'")


def _check_prohibited_language(path: Path, body: str, errors: list[str]) -> None:
    visible = _strip_code_fences(body)
    for pattern in PROHIBITED_PATTERNS:
        if pattern.search(visible):
            errors.append(f"{path}: prohibited trust phrase matched {pattern.pattern!r}")


def main() -> int:
    errors: list[str] = []

    for path in _canonical_pages():
        try:
            data, body = _frontmatter(path)
        except ValueError as exc:
            errors.append(f"{path}: {exc}")
            continue
        _check_frontmatter(path, data, errors)
        _check_sections(path, body, REQUIRED_SECTIONS, errors)
        _check_prohibited_language(path, body, errors)

    for path in _adr_pages():
        try:
            data, body = _frontmatter(path)
        except ValueError as exc:
            errors.append(f"{path}: {exc}")
            continue
        _check_frontmatter(path, data, errors)
        _check_sections(path, body, ADR_SECTIONS, errors)

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    print("documentation checks: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
