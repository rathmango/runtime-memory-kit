from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Optional

from runtime_memory_kit.common import normalize_path, unique_messages
from runtime_memory_kit.config import ProjectConfig
from runtime_memory_kit.knowledge_notes import (
    DURABLE_KINDS,
    TERMINAL_STATUSES,
    VALID_DELIVERY_STATUSES,
    VALID_DEPLOYMENT_STATUSES,
    VALID_MIGRATION_STATUSES,
    VALID_NOTE_STATUSES,
    KnowledgeNote,
    collect_knowledge_notes,
    parse_iso_date,
    split_frontmatter,
)
from runtime_memory_kit.knowledge_targets import resolve_knowledge_target
from runtime_memory_kit.knowledge_verify import REQUIRED_FILES


DEFAULT_FOCUS_MAX_LINES = 80
FOCUS_SOFT_LIMIT = 24
DEFAULT_STALE_DAYS = 45
DEFAULT_INBOX_MAX_DAYS = 21
DEFAULT_ARCHIVE_HEADER_MAX_LINES = 40
LEGACY_ARCHIVE_REQUIRED_HEADINGS = (
    "## Legacy archive",
    "## Read first",
    "## Current canon link",
    "## Do not append here",
)
LEGACY_ARCHIVE_REQUIRED_HEADINGS_NORMALIZED = tuple(
    re.sub(r"\s+", " ", heading.strip().lower()) for heading in LEGACY_ARCHIVE_REQUIRED_HEADINGS
)

MARKDOWN_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
CODE_PATH_RE = re.compile(r"`([^`\n]+)`")
WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    return len(_read_text(path).splitlines())


def _count_non_template_notes(root: Path, section: str) -> list[str]:
    section_root = root / section
    if not section_root.exists():
        return []

    notes: list[str] = []
    for path in sorted(section_root.glob("*.md")):
        name = path.name
        if name == "README.md":
            continue
        if name.endswith("_TEMPLATE.md"):
            continue
        notes.append(name)
    return notes


def _infer_raw_root(target_root: Path) -> Optional[Path]:
    repo_candidate = target_root.parent.parent / "raw"
    if (target_root / "current_focus.md").exists() and repo_candidate.exists():
        return repo_candidate.resolve()

    sibling_candidate = target_root.parent / "raw"
    if sibling_candidate.exists():
        return sibling_candidate.resolve()
    return None


def _display_path(path: Path, base_root: Path) -> str:
    try:
        return normalize_path(path.resolve().relative_to(base_root.resolve()).as_posix())
    except ValueError:
        return path.resolve().as_posix()


def _truthy(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y"}
    return False


def _is_excluded_legacy_note(path: Path, metadata: dict[str, object]) -> bool:
    name = path.name.lower()
    if name == "readme.md":
        return True
    if name == "log.md" or name.endswith("_log.md"):
        return True
    if name.endswith("_template.md"):
        return True
    if name.startswith("generated_") or name.endswith("_generated.md") or ".generated." in name:
        return True
    kind = str(metadata.get("kind", "")).strip().lower()
    if kind == "log":
        return True
    if _truthy(metadata.get("generated")):
        return True
    return False


def _resolve_legacy_roots(
    config: Optional[ProjectConfig],
    legacy_roots_override: Optional[list[str]],
) -> tuple[list[Path], str, Path, list[str]]:
    errors: list[str] = []
    base_root = config.repo_root if config else Path.cwd().resolve()

    if legacy_roots_override is not None:
        raw_roots = legacy_roots_override
        source = "cli"
    elif config is not None:
        source = "config"
        try:
            knowledge_config = config.knowledge
        except ValueError as exc:
            errors.append(str(exc))
            knowledge_config = {}
        raw_roots = knowledge_config.get("legacy_roots", [])
        if raw_roots is None:
            raw_roots = []
        if not isinstance(raw_roots, list):
            errors.append("runtime-memory.config.json 의 knowledge.legacy_roots 는 array여야 합니다.")
            raw_roots = []
    else:
        raw_roots = []
        source = "none"

    resolved: list[Path] = []
    seen: set[Path] = set()
    for index, value in enumerate(raw_roots, start=1):
        if not isinstance(value, str) or not value.strip():
            errors.append(f"knowledge legacy root #{index} 가 비어 있거나 string이 아닙니다.")
            continue
        candidate = Path(value.strip()).expanduser()
        path = candidate.resolve() if candidate.is_absolute() else (base_root / candidate).resolve()
        if path in seen:
            continue
        seen.add(path)
        resolved.append(path)

    return resolved, source, base_root, errors


def _collect_legacy_archive_notes(
    roots: list[Path],
) -> tuple[list[Path], list[str], list[str]]:
    notes: list[Path] = []
    errors: list[str] = []
    warnings: list[str] = []
    seen: set[Path] = set()

    for root in roots:
        if not root.exists():
            errors.append(f"configured legacy root가 없습니다: {root.as_posix()}")
            continue

        if root.is_file():
            candidates = [root] if root.suffix.lower() == ".md" else []
            if not candidates:
                errors.append(f"configured legacy root가 markdown note가 아닙니다: {root.as_posix()}")
                continue
        else:
            candidates = sorted(root.rglob("*.md"))
            if not candidates:
                warnings.append(f"configured legacy root `{root.as_posix()}` 아래에 markdown note가 없습니다.")

        for candidate in candidates:
            resolved_candidate = candidate.resolve()
            if resolved_candidate in seen:
                continue
            metadata, _ = split_frontmatter(_read_text(candidate))
            if _is_excluded_legacy_note(candidate, metadata):
                continue
            seen.add(resolved_candidate)
            notes.append(candidate)

    return notes, errors, warnings


def _normalize_heading(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _extract_section_lines(lines: list[str], start_index: int) -> list[str]:
    end_index = len(lines)
    for index in range(start_index + 1, len(lines)):
        if lines[index].strip().startswith("## "):
            end_index = index
            break
    return [line for line in lines[start_index + 1 : end_index] if line.strip()]


def _extract_raw_references(text: str) -> list[str]:
    matches: list[str] = []
    for regex in (MARKDOWN_LINK_RE, CODE_PATH_RE, WIKILINK_RE):
        matches.extend(regex.findall(text))
    return matches


def _resolve_reference_candidates(
    raw_reference: str,
    *,
    note_path: Path,
    repo_root: Optional[Path],
) -> list[Path]:
    reference = raw_reference.strip().strip("'\"`")
    if not reference:
        return []
    if reference.startswith("http://") or reference.startswith("https://"):
        return []
    if reference.startswith("command:") or reference.startswith("repo "):
        return []

    reference = reference.split("#", 1)[0].split("?", 1)[0].strip()
    if not reference:
        return []
    if "*" in reference or "<" in reference or ">" in reference:
        return []

    candidate = Path(reference)
    if not candidate.suffix:
        candidate = candidate.with_suffix(".md")

    candidates: list[Path] = []
    if candidate.is_absolute():
        candidates.append(candidate.resolve())
    else:
        candidates.append((note_path.parent / candidate).resolve())
        if repo_root is not None:
            candidates.append((repo_root / candidate).resolve())

    resolved: list[Path] = []
    seen: set[Path] = set()
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        resolved.append(path)
    return resolved


def _resolve_current_canon_links(
    section_text: str,
    *,
    note_path: Path,
    knowledge_root: Path,
    repo_root: Optional[Path],
) -> list[str]:
    links: list[str] = []
    seen: set[str] = set()

    for raw_reference in _extract_raw_references(section_text):
        for candidate in _resolve_reference_candidates(
            raw_reference,
            note_path=note_path,
            repo_root=repo_root,
        ):
            if candidate.suffix.lower() != ".md" or not candidate.exists():
                continue
            try:
                relative = candidate.relative_to(knowledge_root.resolve())
            except ValueError:
                continue
            normalized = normalize_path(relative.as_posix())
            if normalized in seen:
                continue
            seen.add(normalized)
            links.append(normalized)

    return links


def _lint_legacy_archive_note(
    note_path: Path,
    *,
    knowledge_root: Path,
    repo_root: Optional[Path],
    header_max_lines: int,
    display_root: Path,
) -> list[str]:
    errors: list[str] = []
    relative_path = _display_path(note_path, display_root)
    _, body = split_frontmatter(_read_text(note_path))
    lines = body.splitlines()

    heading_positions: dict[str, int] = {}
    for index, line in enumerate(lines[:header_max_lines]):
        normalized = _normalize_heading(line)
        if normalized in LEGACY_ARCHIVE_REQUIRED_HEADINGS_NORMALIZED and normalized not in heading_positions:
            heading_positions[normalized] = index

    previous_position = -1
    for heading, normalized in zip(
        LEGACY_ARCHIVE_REQUIRED_HEADINGS,
        LEGACY_ARCHIVE_REQUIRED_HEADINGS_NORMALIZED,
    ):
        position = heading_positions.get(normalized)
        if position is None:
            errors.append(
                f"{relative_path} 는 legacy archive note인데 상단 {header_max_lines}줄 안에 `{heading}` 가 없습니다."
            )
            continue
        if position <= previous_position:
            errors.append(f"{relative_path} 의 legacy archive header 순서가 올바르지 않습니다.")
            continue
        previous_position = position

        section_lines = _extract_section_lines(lines, position)
        if not section_lines:
            errors.append(f"{relative_path} 의 `{heading}` 섹션이 비어 있습니다.")
            continue

        if normalized == _normalize_heading("## Current canon link"):
            canon_links = _resolve_current_canon_links(
                "\n".join(section_lines),
                note_path=note_path,
                knowledge_root=knowledge_root,
                repo_root=repo_root,
            )
            if not canon_links:
                errors.append(
                    f"{relative_path} 의 `## Current canon link` 섹션에는 현재 knowledge root 안 note 링크가 최소 1개 있어야 합니다."
                )

    return errors


def _build_inbound_map(notes: dict[str, KnowledgeNote]) -> dict[str, list[str]]:
    inbound: dict[str, list[str]] = {relative_path: [] for relative_path in notes}
    for note in notes.values():
        for outbound in note.outbound_links:
            if outbound in inbound:
                inbound[outbound].append(note.relative_path)
    return inbound


def _validate_note_metadata(
    note: KnowledgeNote,
    *,
    notes: dict[str, KnowledgeNote],
    inbound_map: dict[str, list[str]],
    stale_days: int,
    today: date,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if note.kind not in DURABLE_KINDS:
        return errors, warnings

    if not note.metadata:
        errors.append(f"{note.relative_path} 에 frontmatter metadata가 없습니다.")
        return errors, warnings

    status = note.status
    if not status:
        errors.append(f"{note.relative_path} 에 `status` metadata가 없습니다.")
    elif status not in VALID_NOTE_STATUSES:
        errors.append(
            f"{note.relative_path} 의 status `{status}` 가 유효하지 않습니다. "
            "active/open/superseded/deprecated 중 하나여야 합니다."
        )

    confirmed = note.last_confirmed_at
    confirmed_date = parse_iso_date(confirmed) if confirmed else None
    if not confirmed:
        errors.append(f"{note.relative_path} 에 `last_confirmed_at` metadata가 없습니다.")
    elif confirmed_date is None:
        errors.append(f"{note.relative_path} 의 last_confirmed_at `{confirmed}` 를 ISO date로 해석할 수 없습니다.")
    elif status and status not in TERMINAL_STATUSES:
        age = (today - confirmed_date).days
        if age > stale_days:
            warnings.append(
                f"{note.relative_path} 는 active/open note인데 {age}일 동안 confirm되지 않았습니다. "
                f"last_confirmed_at 을 갱신하거나 status를 조정하세요."
            )

    if note.kind in {"decision", "experiment"} and not note.sources:
        errors.append(f"{note.relative_path} 는 `sources` metadata가 비어 있습니다.")

    delivery_status = note.delivery_status
    if delivery_status and delivery_status not in VALID_DELIVERY_STATUSES:
        errors.append(
            f"{note.relative_path} 의 delivery_status `{delivery_status}` 가 유효하지 않습니다. "
            "not_started/implemented_local/committed/pushed/abandoned 중 하나여야 합니다."
        )

    deployment_status = note.deployment_status
    if deployment_status and deployment_status not in VALID_DEPLOYMENT_STATUSES:
        errors.append(
            f"{note.relative_path} 의 deployment_status `{deployment_status}` 가 유효하지 않습니다. "
            "unknown/not_needed/pending/deployed 중 하나여야 합니다."
        )

    migration_status = note.migration_status
    if migration_status and migration_status not in VALID_MIGRATION_STATUSES:
        errors.append(
            f"{note.relative_path} 의 migration_status `{migration_status}` 가 유효하지 않습니다. "
            "unknown/not_needed/pending/applied 중 하나여야 합니다."
        )

    if note.kind == "experiment":
        if delivery_status == "implemented_local" and not note.change_paths:
            warnings.append(
                f"{note.relative_path} 는 delivery_status 가 implemented_local 인데 `change_paths` metadata가 없습니다. "
                "closeout note라면 어떤 변경과 연결되는지 남기세요."
            )
        if delivery_status in {"committed", "pushed"} and not note.commits:
            warnings.append(
                f"{note.relative_path} 는 delivery_status 가 {delivery_status} 인데 `commits` metadata가 없습니다. "
                "commit SHA를 남겨 local change와 repo state를 연결하세요."
            )
        if delivery_status == "pushed" and not note.pushes:
            warnings.append(
                f"{note.relative_path} 는 delivery_status 가 pushed 인데 `pushes` metadata가 없습니다. "
                "어느 remote/ref까지 반영됐는지 남기세요."
            )
        if deployment_status == "deployed" and not note.deployments:
            warnings.append(
                f"{note.relative_path} 는 deployment_status 가 deployed 인데 `deployments` metadata가 없습니다. "
                "배포 target이나 operation note를 남기세요."
            )
        if migration_status == "applied" and not note.migrations:
            warnings.append(
                f"{note.relative_path} 는 migration_status 가 applied 인데 `migrations` metadata가 없습니다. "
                "적용한 migration id나 파일을 남기세요."
            )

    if status == "superseded":
        superseded_by = note.superseded_by
        if not superseded_by:
            errors.append(f"{note.relative_path} 는 superseded 상태인데 `superseded_by` 가 없습니다.")
        elif superseded_by not in notes:
            errors.append(
                f"{note.relative_path} 의 superseded_by `{superseded_by}` 가 현재 knowledge wiki note를 가리키지 않습니다."
            )

    if note.kind in DURABLE_KINDS:
        inbound = inbound_map.get(note.relative_path, [])
        outbound_local = [link for link in note.outbound_links if link in notes]
        if not inbound and not outbound_local:
            warnings.append(
                f"{note.relative_path} 는 inbound/outbound note link가 없습니다. "
                "hub나 related note에서 연결해 orphan note가 되지 않게 하세요."
            )

    if status and status not in TERMINAL_STATUSES:
        for outbound in note.outbound_links:
            linked = notes.get(outbound)
            if not linked:
                continue
            if linked.status == "superseded":
                warnings.append(
                    f"{note.relative_path} 가 superseded note `{linked.relative_path}` 를 아직 직접 가리키고 있습니다. "
                    "active canon에서 제거하거나 새 note로 교체하세요."
                )

    return errors, warnings


def _check_broken_links(notes: dict[str, KnowledgeNote]) -> list[str]:
    errors: list[str] = []
    note_paths = set(notes)
    for note in notes.values():
        for outbound in note.outbound_links:
            if outbound not in note_paths:
                errors.append(
                    f"{note.relative_path} 가 존재하지 않는 knowledge note `{outbound}` 를 가리킵니다."
                )
    return errors


def _lint_raw_inbox(raw_root: Optional[Path], inbox_max_days: int, today: date) -> list[str]:
    warnings: list[str] = []
    if raw_root is None:
        return warnings

    inbox_root = raw_root / "inbox"
    if not inbox_root.exists():
        return warnings

    for path in sorted(inbox_root.rglob("*")):
        if not path.is_file():
            continue
        if path.name == "README.md":
            continue
        age = (today - date.fromtimestamp(path.stat().st_mtime)).days
        if age > inbox_max_days:
            relative = path.relative_to(raw_root).as_posix()
            warnings.append(
                f"raw inbox note `{relative}` 가 {age}일째 inbox에 머물고 있습니다. "
                "sources/로 승격하거나 archive/삭제를 결정하세요."
            )
    return warnings


def run_knowledge_lint(
    target: str,
    focus_max_lines: int = DEFAULT_FOCUS_MAX_LINES,
    stale_days: int = DEFAULT_STALE_DAYS,
    inbox_max_days: int = DEFAULT_INBOX_MAX_DAYS,
    *,
    config: Optional[ProjectConfig] = None,
    legacy_roots: Optional[list[str]] = None,
) -> tuple[int, str]:
    target_root = resolve_knowledge_target(
        target,
        repo_root=config.repo_root.as_posix() if config else None,
    ).target_root
    errors: list[str] = []
    warnings: list[str] = []

    for relative_path in REQUIRED_FILES:
        if not (target_root / relative_path).exists():
            errors.append(f"필수 knowledge file이 없습니다: {relative_path}")

    focus_lines = _count_lines(target_root / "current_focus.md")
    area_notes = _count_non_template_notes(target_root, "areas")
    decision_notes = _count_non_template_notes(target_root, "decisions")
    experiment_notes = _count_non_template_notes(target_root, "experiments")

    if focus_lines > focus_max_lines:
        errors.append(
            f"current_focus.md 가 {focus_lines}줄입니다. "
            f"{focus_max_lines}줄 이하 dashboard로 유지하고 reasoning은 areas/decisions/experiments로 승격하세요."
        )

    if not (area_notes or decision_notes or experiment_notes):
        warnings.append(
            "durable note가 아직 없습니다. bootstrap starter notes가 없거나, "
            "wiki가 템플릿만 남은 상태일 수 있습니다."
        )

    if focus_lines > FOCUS_SOFT_LIMIT and not (area_notes or decision_notes or experiment_notes):
        warnings.append(
            "current_focus.md 가 이미 한 screen을 넘는데 durable note가 없습니다. "
            "current_focus를 session dump로 키우지 말고 areas/decisions/experiments로 승격하세요."
        )

    if experiment_notes and not (area_notes or decision_notes):
        warnings.append(
            "experiment note는 있는데 promoted area/decision page가 없습니다. "
            "반복해서 쓸 결론이면 durable page로 승격하세요."
        )

    notes = collect_knowledge_notes(target_root)
    inbound_map = _build_inbound_map(notes)
    today = date.today()

    errors.extend(_check_broken_links(notes))

    metadata_notes = 0
    for note in notes.values():
        if note.kind in DURABLE_KINDS:
            metadata_notes += 1
        note_errors, note_warnings = _validate_note_metadata(
            note,
            notes=notes,
            inbound_map=inbound_map,
            stale_days=stale_days,
            today=today,
        )
        errors.extend(note_errors)
        warnings.extend(note_warnings)

    raw_root = _infer_raw_root(target_root)
    warnings.extend(_lint_raw_inbox(raw_root, inbox_max_days, today))

    resolved_legacy_roots, legacy_root_source, display_root, legacy_root_errors = _resolve_legacy_roots(
        config=config,
        legacy_roots_override=legacy_roots,
    )
    errors.extend(legacy_root_errors)

    legacy_notes: list[Path] = []
    if resolved_legacy_roots:
        legacy_notes, legacy_collect_errors, legacy_collect_warnings = _collect_legacy_archive_notes(
            resolved_legacy_roots
        )
        errors.extend(legacy_collect_errors)
        warnings.extend(legacy_collect_warnings)
        for legacy_note in legacy_notes:
            errors.extend(
                _lint_legacy_archive_note(
                    legacy_note,
                    knowledge_root=target_root,
                    repo_root=(config.repo_root if config else None),
                    header_max_lines=DEFAULT_ARCHIVE_HEADER_MAX_LINES,
                    display_root=display_root,
                )
            )

    errors = unique_messages(errors)
    warnings = unique_messages(warnings)

    lines = [
        "knowledge wiki lint",
        f"- target: {target_root.as_posix()}",
        f"- current_focus_lines: {focus_lines}",
        f"- area_notes: {len(area_notes)}",
        f"- decision_notes: {len(decision_notes)}",
        f"- experiment_notes: {len(experiment_notes)}",
        f"- metadata_checked: {metadata_notes}",
        f"- stale_days: {stale_days}",
        f"- raw_root: {(raw_root.as_posix() if raw_root else 'not found')}",
        f"- legacy_roots_source: {legacy_root_source}",
        f"- legacy_roots: {len(resolved_legacy_roots)}",
        f"- legacy_archive_notes: {len(legacy_notes)}",
    ]
    if errors:
        lines.append("- errors:")
        lines.extend(f"  - {message}" for message in errors)
    if warnings:
        lines.append("- warnings:")
        lines.extend(f"  - {message}" for message in warnings)
    if not errors and not warnings:
        lines.append("- status: clean")
    elif not errors:
        lines.append("- status: warn")
    else:
        lines.append("- status: blocked")

    return (1 if errors else 0), "\n".join(lines)
