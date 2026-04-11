from __future__ import annotations

from pathlib import Path

from runtime_memory_kit.common import unique_messages
from runtime_memory_kit.knowledge_verify import REQUIRED_FILES

DEFAULT_FOCUS_MAX_LINES = 80
FOCUS_SOFT_LIMIT = 24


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


def run_knowledge_lint(target: str, focus_max_lines: int = DEFAULT_FOCUS_MAX_LINES) -> tuple[int, str]:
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

    errors = unique_messages(errors)
    warnings = unique_messages(warnings)

    lines = [
        "knowledge wiki lint",
        f"- target: {target_root.as_posix()}",
        f"- current_focus_lines: {focus_lines}",
        f"- area_notes: {len(area_notes)}",
        f"- decision_notes: {len(decision_notes)}",
        f"- experiment_notes: {len(experiment_notes)}",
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
