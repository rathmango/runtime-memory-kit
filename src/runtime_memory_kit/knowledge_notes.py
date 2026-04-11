from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Optional

from runtime_memory_kit.common import normalize_path


DURABLE_KINDS = {"area", "decision", "experiment"}
VALID_NOTE_STATUSES = {"active", "open", "superseded", "deprecated"}
TERMINAL_STATUSES = {"superseded", "deprecated"}
VALID_DELIVERY_STATUSES = {
    "not_started",
    "implemented_local",
    "committed",
    "pushed",
    "abandoned",
}
VALID_DEPLOYMENT_STATUSES = {
    "unknown",
    "not_needed",
    "pending",
    "deployed",
}
VALID_MIGRATION_STATUSES = {
    "unknown",
    "not_needed",
    "pending",
    "applied",
}
ROOT_RELATIVE_PREFIXES = ("areas/", "decisions/", "experiments/", "product/", "algorithms/")

MARKDOWN_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
CODE_PATH_RE = re.compile(r"`([^`\n]+)`")
WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")


@dataclass
class KnowledgeNote:
    path: Path
    relative_path: str
    kind: str
    title: str
    headings: list[str]
    body: str
    metadata: dict[str, Any]
    outbound_links: list[str]
    source_refs: list[str]

    @property
    def status(self) -> str:
        value = self.metadata.get("status", "")
        if isinstance(value, str):
            return value.strip().lower()
        return ""

    @property
    def last_confirmed_at(self) -> str:
        value = self.metadata.get("last_confirmed_at", "")
        if isinstance(value, str):
            return value.strip()
        return ""

    @property
    def sources(self) -> list[str]:
        return metadata_list(self.metadata.get("sources"))

    @property
    def superseded_by(self) -> str:
        value = self.metadata.get("superseded_by", "")
        if isinstance(value, str):
            return value.strip()
        return ""

    @property
    def delivery_status(self) -> str:
        value = self.metadata.get("delivery_status", "")
        if isinstance(value, str):
            return value.strip().lower()
        return ""

    @property
    def deployment_status(self) -> str:
        value = self.metadata.get("deployment_status", "")
        if isinstance(value, str):
            return value.strip().lower()
        return ""

    @property
    def migration_status(self) -> str:
        value = self.metadata.get("migration_status", "")
        if isinstance(value, str):
            return value.strip().lower()
        return ""

    @property
    def change_paths(self) -> list[str]:
        return metadata_list(self.metadata.get("change_paths"))

    @property
    def runtime_rule_ids(self) -> list[str]:
        return metadata_list(self.metadata.get("runtime_rule_ids"))

    @property
    def required_runtime_docs(self) -> list[str]:
        return metadata_list(self.metadata.get("required_runtime_docs"))

    @property
    def commits(self) -> list[str]:
        return metadata_list(self.metadata.get("commits"))

    @property
    def pushes(self) -> list[str]:
        return metadata_list(self.metadata.get("pushes"))

    @property
    def deployments(self) -> list[str]:
        return metadata_list(self.metadata.get("deployments"))

    @property
    def migrations(self) -> list[str]:
        return metadata_list(self.metadata.get("migrations"))


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_index: Optional[int] = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end_index = index
            break
    if end_index is None:
        return {}, text

    metadata = _parse_frontmatter_lines(lines[1:end_index])
    body = "\n".join(lines[end_index + 1 :]).lstrip("\n")
    return metadata, body


def _parse_frontmatter_lines(lines: list[str]) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    active_list_key: Optional[str] = None

    for raw_line in lines:
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith("- "):
            if active_list_key is None:
                continue
            metadata.setdefault(active_list_key, [])
            value = stripped[2:].strip().strip("'\"`")
            if value:
                metadata[active_list_key].append(value)
            continue

        if ":" not in line:
            active_list_key = None
            continue

        key, raw_value = line.split(":", 1)
        key = key.strip()
        value = raw_value.strip()

        if not value:
            metadata[key] = []
            active_list_key = key
            continue

        metadata[key] = value.strip("'\"`")
        active_list_key = None

    return metadata


def render_frontmatter(metadata: dict[str, Any]) -> str:
    lines = ["---"]
    for key, value in metadata.items():
        if value is None:
            continue
        if isinstance(value, list):
            if not value:
                continue
            lines.append(f"{key}:")
            for item in value:
                item_text = str(item).strip()
                if item_text:
                    lines.append(f"  - {item_text}")
            continue
        value_text = str(value).strip()
        if value_text:
            lines.append(f"{key}: {value_text}")
    lines.append("---")
    return "\n".join(lines)


def compose_note(body: str, metadata: Optional[dict[str, Any]] = None) -> str:
    content = body.strip() + "\n"
    if not metadata:
        return content
    return render_frontmatter(metadata) + "\n\n" + content


def metadata_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        stripped = value.strip()
        return [stripped] if stripped else []
    return []


def parse_iso_date(value: str) -> Optional[date]:
    stripped = value.strip()
    if not stripped:
        return None
    candidate = stripped[:10]
    try:
        return date.fromisoformat(candidate)
    except ValueError:
        return None


def infer_note_kind(relative_path: str) -> str:
    normalized = normalize_path(relative_path)
    if normalized.endswith("README.md"):
        return "hub"
    if normalized.startswith("areas/") and not normalized.endswith("AREA_TEMPLATE.md"):
        return "area"
    if normalized.startswith("decisions/") and not normalized.endswith("DECISION_TEMPLATE.md"):
        return "decision"
    if normalized.startswith("experiments/") and not normalized.endswith("EXPERIMENT_TEMPLATE.md"):
        return "experiment"
    if normalized.startswith("product/") or normalized.startswith("algorithms/"):
        return "hub"
    if normalized == "current_focus.md":
        return "dashboard"
    if normalized == "index.md":
        return "index"
    if normalized == "log.md":
        return "log"
    if normalized == "bootstrap_assessment.md":
        return "assessment"
    return "other"


def parse_knowledge_note(root: Path, path: Path) -> KnowledgeNote:
    relative_path = normalize_path(path.relative_to(root).as_posix())
    text = read_text(path)
    metadata, body = split_frontmatter(text)
    headings = [line.strip() for line in body.splitlines() if line.lstrip().startswith("#")]
    title = headings[0].lstrip("#").strip() if headings else path.stem
    return KnowledgeNote(
        path=path,
        relative_path=relative_path,
        kind=infer_note_kind(relative_path),
        title=title,
        headings=headings,
        body=body,
        metadata=metadata,
        outbound_links=sorted(set(extract_local_note_links(body, path, root))),
        source_refs=extract_source_refs(body),
    )


def iter_knowledge_notes(root: Path, *, include_templates: bool = False) -> Iterable[KnowledgeNote]:
    for path in sorted(root.rglob("*.md")):
        relative_path = normalize_path(path.relative_to(root).as_posix())
        if not include_templates and relative_path.endswith("_TEMPLATE.md"):
            continue
        yield parse_knowledge_note(root, path)


def collect_knowledge_notes(root: Path, *, include_templates: bool = False) -> dict[str, KnowledgeNote]:
    return {
        note.relative_path: note
        for note in iter_knowledge_notes(root, include_templates=include_templates)
    }


def sanitize_local_note_reference(raw_reference: str) -> Optional[str]:
    reference = raw_reference.strip().strip("'\"`")
    if not reference:
        return None
    if reference.startswith("http://") or reference.startswith("https://"):
        return None
    if reference.startswith("command:"):
        return None
    if reference.startswith("repo "):
        return None

    reference = reference.split("#", 1)[0].split("?", 1)[0].strip()
    if not reference:
        return None
    if "*" in reference or "<" in reference or ">" in reference:
        return None
    if reference in {"/", ".", ".."}:
        return None
    if reference.endswith("/"):
        return None
    if reference.startswith("/") and not reference.lower().endswith(".md"):
        return None

    candidate = Path(reference)
    if candidate.name in {"", ".", ".."}:
        return None
    return reference


def resolve_local_note_reference(note_path: Path, raw_reference: str, root: Path) -> Optional[str]:
    reference = sanitize_local_note_reference(raw_reference)
    if not reference:
        return None

    candidate = Path(reference)
    if not candidate.suffix:
        candidate = candidate.with_suffix(".md")

    resolution_candidates: list[Path] = []
    if candidate.is_absolute():
        resolution_candidates.append(candidate.resolve())
    elif reference.startswith("."):
        resolution_candidates.append((note_path.parent / candidate).resolve())
    elif "/" in reference:
        if reference.startswith(ROOT_RELATIVE_PREFIXES):
            resolution_candidates.append((root / candidate).resolve())
        else:
            resolution_candidates.append((root / candidate).resolve())
    else:
        resolution_candidates.append((note_path.parent / candidate).resolve())
        resolution_candidates.append((root / candidate).resolve())

    for resolved in resolution_candidates:
        try:
            relative = resolved.relative_to(root.resolve())
        except ValueError:
            continue
        if resolved.suffix.lower() != ".md":
            continue
        if not resolved.exists():
            if "/" in reference and not reference.startswith("."):
                continue
            if not reference.startswith("."):
                continue
            continue
        return normalize_path(relative.as_posix())
    return None


def extract_local_note_links(body: str, note_path: Path, root: Path) -> list[str]:
    matches: list[str] = []
    for regex in (MARKDOWN_LINK_RE, CODE_PATH_RE, WIKILINK_RE):
        for raw_match in regex.findall(body):
            resolved = resolve_local_note_reference(note_path, raw_match, root)
            if resolved:
                matches.append(resolved)
    return matches


def extract_source_refs(body: str) -> list[str]:
    refs: list[str] = []
    for regex in (MARKDOWN_LINK_RE, WIKILINK_RE):
        for raw_match in regex.findall(body):
            reference = raw_match.strip().strip("'\"`")
            if not reference:
                continue
            if reference.startswith(("http://", "https://", "command:")):
                continue
            reference = reference.split("#", 1)[0].split("?", 1)[0].strip()
            if not reference:
                continue
            refs.append(normalize_path(reference))
    seen: set[str] = set()
    ordered: list[str] = []
    for ref in refs:
        if ref in seen:
            continue
        seen.add(ref)
        ordered.append(ref)
    return ordered
