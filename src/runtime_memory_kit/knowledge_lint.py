from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Optional

from runtime_memory_kit.common import unique_messages
from runtime_memory_kit.knowledge_notes import (
    DURABLE_KINDS,
    TERMINAL_STATUSES,
    VALID_NOTE_STATUSES,
    KnowledgeNote,
    collect_knowledge_notes,
    parse_iso_date,
)
from runtime_memory_kit.knowledge_verify import REQUIRED_FILES


DEFAULT_FOCUS_MAX_LINES = 80
FOCUS_SOFT_LIMIT = 24
DEFAULT_STALE_DAYS = 45
DEFAULT_INBOX_MAX_DAYS = 21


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
) -> tuple[int, str]:
    target_root = Path(target).expanduser().resolve()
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
