from __future__ import annotations

from runtime_memory_kit.common import unique_messages
from runtime_memory_kit.knowledge_targets import resolve_knowledge_target


REQUIRED_FILES = (
    "README.md",
    "index.md",
    "schema.md",
    "current_focus.md",
    "runtime_bridge.md",
    "log.md",
    "ingest_playbook.md",
    "lint_playbook.md",
    "product/README.md",
    "algorithms/README.md",
    "areas/AREA_TEMPLATE.md",
    "areas/project_loop.md",
    "areas/production_surface.md",
    "areas/system_contract.md",
    "areas/agent_operating_model.md",
    "areas/legacy_deep_notes.md",
    "decisions/README.md",
    "decisions/DECISION_TEMPLATE.md",
    "decisions/repo_runtime_vs_shared_knowledge.md",
    "decisions/primary_flow_before_lab.md",
    "decisions/single_canon_with_thin_bridges.md",
    "experiments/README.md",
    "experiments/EXPERIMENT_TEMPLATE.md",
    "experiments/knowledge_wiki_bootstrap.md",
    "experiments/agent_stack_bootstrap.md",
)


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


def run_knowledge_verify(
    target: str,
    *,
    repo_root: str | None = None,
    config_path: str | None = None,
) -> tuple[int, str]:
    target_root = resolve_knowledge_target(target, repo_root=repo_root, config_path=config_path).target_root
    errors: list[str] = []

    for relative_path in REQUIRED_FILES:
        if not (target_root / relative_path).exists():
            errors.append(f"필수 knowledge file이 없습니다: {relative_path}")

    area_notes = _count_non_template_notes(target_root, "areas")
    decision_notes = _count_non_template_notes(target_root, "decisions")
    experiment_notes = _count_non_template_notes(target_root, "experiments")

    if len(area_notes) < 4:
        errors.append(
            "starter durable area page가 너무 적습니다. "
            "project_loop / production_surface / system_contract / agent_operating_model 같은 starter page를 유지하세요."
        )
    if len(decision_notes) < 2:
        errors.append(
            "starter decision page가 너무 적습니다. "
            "repo_runtime_vs_shared_knowledge와 최소 한 개 이상의 active decision을 유지하세요."
        )
    if len(experiment_notes) < 2:
        errors.append(
            "starter experiment page가 너무 적습니다. "
            "bootstrap rationale와 최근 scoped investigation note를 유지하세요."
        )

    errors = unique_messages(errors)
    lines = [
        "knowledge wiki verify",
        f"- target: {target_root.as_posix()}",
        f"- checked: {len(REQUIRED_FILES)} files",
        f"- area_notes: {len(area_notes)}",
        f"- decision_notes: {len(decision_notes)}",
        f"- experiment_notes: {len(experiment_notes)}",
    ]
    if errors:
        lines.append("- errors:")
        lines.extend(f"  - {message}" for message in errors)
        lines.append("- status: blocked")
        return 1, "\n".join(lines)

    lines.append("- status: clean")
    return 0, "\n".join(lines)
