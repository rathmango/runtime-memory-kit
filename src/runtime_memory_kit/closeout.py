from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Optional

from runtime_memory_kit.common import normalize_path
from runtime_memory_kit.config import ProjectConfig, find_config, load_project_config
from runtime_memory_kit.gate import GateEvaluation, evaluate_gate
from runtime_memory_kit.knowledge_notes import (
    VALID_DELIVERY_STATUSES,
    VALID_DEPLOYMENT_STATUSES,
    VALID_MIGRATION_STATUSES,
    collect_knowledge_notes,
    compose_note,
    metadata_list,
    read_text,
    split_frontmatter,
)
DELIVERY_STATUS_ORDER = {
    "not_started": 0,
    "implemented_local": 1,
    "committed": 2,
    "pushed": 3,
    "abandoned": -1,
}
CHECKABLE_DELIVERY_STATUSES = (
    "not_started",
    "implemented_local",
    "committed",
    "pushed",
)
METADATA_ORDER = (
    "kind",
    "status",
    "delivery_status",
    "deployment_status",
    "migration_status",
    "last_confirmed_at",
    "delivery_updated_at",
    "sources",
    "change_paths",
    "runtime_rule_ids",
    "required_runtime_docs",
    "commits",
    "pushes",
    "deployments",
    "migrations",
    "superseded_by",
)


@dataclass(frozen=True)
class CloseoutMatch:
    relative_path: str
    delivery_status: str
    deployment_status: str
    migration_status: str
    matching_paths: list[str]


def _today_iso() -> str:
    return date.today().isoformat()


def _now_iso() -> str:
    return datetime.now().astimezone().replace(microsecond=0).isoformat()


def _slugify(value: str) -> str:
    token = re.sub(r"[^a-zA-Z0-9._-]+", "-", str(value or "").strip().lower()).strip("-")
    return token or "closeout"


def _ordered_metadata(metadata: dict[str, object]) -> dict[str, object]:
    ordered: dict[str, object] = {}
    for key in METADATA_ORDER:
        value = metadata.get(key)
        if value in (None, "", []):
            continue
        ordered[key] = value
    for key, value in metadata.items():
        if key in ordered or value in (None, "", []):
            continue
        ordered[key] = value
    return ordered


def _normalized_list(values: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for raw_value in values:
        value = normalize_path(str(raw_value or "")).strip()
        if not value or value in seen:
            continue
        seen.add(value)
        out.append(value)
    return out


def _merge_lists(*groups: list[str]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for group in groups:
        for raw_value in group:
            value = str(raw_value or "").strip()
            if not value or value in seen:
                continue
            seen.add(value)
            merged.append(value)
    return merged


def _repo_source(path: str) -> str:
    return f"repo {normalize_path(path)}"


def _format_inline_paths(paths: list[str], *, limit: int = 6) -> str:
    visible = [f"`{path}`" for path in paths[:limit]]
    if len(paths) > limit:
        visible.append(f"... {len(paths) - limit} more")
    return ", ".join(visible) if visible else "(none)"


def _load_optional_project_config(
    *,
    repo_root: Optional[str],
    config_path: Optional[str],
) -> Optional[ProjectConfig]:
    try:
        if repo_root or config_path:
            return load_project_config(repo_root=repo_root, config_path=config_path)
        found = find_config(Path.cwd())
        return load_project_config(config_path=found.as_posix())
    except ValueError:
        return None


def _resolve_note_path(target_root: Path, note: Optional[str], title: str, slug: Optional[str]) -> tuple[Path, str]:
    if note:
        candidate = Path(note.strip()).expanduser()
        path = candidate.resolve() if candidate.is_absolute() else (target_root / candidate).resolve()
        try:
            relative_path = normalize_path(path.relative_to(target_root.resolve()).as_posix())
        except ValueError as exc:
            raise ValueError("closeout note path는 target root 안에 있어야 합니다.") from exc
        return path, relative_path

    token = _slugify(slug or title)
    relative_path = normalize_path(f"experiments/{_today_iso()}_{token}.md")
    return (target_root / relative_path).resolve(), relative_path


def _section_bounds(lines: list[str], heading: str) -> tuple[int, int] | None:
    for index, line in enumerate(lines):
        if line.strip() != heading:
            continue
        end = len(lines)
        for next_index in range(index + 1, len(lines)):
            if lines[next_index].strip().startswith("## "):
                end = next_index
                break
        return index, end
    return None


def _append_bullets(body: str, heading: str, bullets: list[str]) -> str:
    clean_bullets = [str(bullet).strip() for bullet in bullets if str(bullet).strip()]
    if not clean_bullets:
        return body.strip() + ("\n" if body.strip() else "")

    lines = body.splitlines()
    bounds = _section_bounds(lines, heading)
    rendered = [f"- {bullet}" for bullet in clean_bullets]

    if bounds is None:
        while lines and not lines[-1].strip():
            lines.pop()
        if lines:
            lines.append("")
        lines.append(heading)
        lines.extend(rendered)
        lines.append("")
        return "\n".join(lines).strip() + "\n"

    start, end = bounds
    section_lines = lines[start + 1 : end]
    section_text = "\n".join(section_lines).lower()
    additions = [line for line in rendered if line.lower() not in section_text]
    if not additions:
        return body.strip() + "\n"

    while section_lines and not section_lines[-1].strip():
        section_lines.pop()
    section_lines.extend(additions)
    new_lines = lines[: start + 1] + section_lines + [""] + lines[end:]
    return "\n".join(new_lines).strip() + "\n"


def _build_new_body(
    *,
    title: str,
    problem: str,
    hypothesis: str,
    change: str,
    evidence: str,
    outcome: str,
    promoted_rule: str,
    lifecycle_line: str,
    changed_paths: list[str],
    gate_evaluation: Optional[GateEvaluation],
) -> str:
    runtime_impact: list[str] = []
    if changed_paths:
        runtime_impact.append(f"touched paths: {_format_inline_paths(changed_paths)}")
    if gate_evaluation and gate_evaluation.active_rule_ids:
        runtime_impact.append(
            "matched runtime rules: " + ", ".join(f"`{rule_id}`" for rule_id in gate_evaluation.active_rule_ids)
        )
    if gate_evaluation and gate_evaluation.required_docs:
        runtime_impact.append(
            "required runtime docs: " + ", ".join(f"`{path}`" for path in gate_evaluation.required_docs)
        )
    if gate_evaluation and gate_evaluation.missing_docs:
        runtime_impact.append(
            "missing runtime docs at open: " + ", ".join(f"`{path}`" for path in gate_evaluation.missing_docs)
        )

    sections = [
        f"# {title}",
        "",
        "## Problem",
        f"- {problem or '무엇을 알아냈는지, 무엇이 막혔는지 적는다.'}",
        "",
        "## Hypothesis",
        f"- {hypothesis or '왜 이 change가 필요했는지 적는다.'}",
        "",
        "## Change",
        f"- {change or '실제로 바꾼 것과 확인한 것을 적는다.'}",
        "",
        "## Runtime Impact",
    ]
    if runtime_impact:
        sections.extend(f"- {line}" for line in runtime_impact)
    else:
        sections.append("- runtime/doc impact를 적는다.")

    sections.extend(
        [
            "",
            "## Evidence",
            f"- {evidence or '로그, 테스트, UI observation, diff reasoning 같은 근거를 적는다.'}",
            "",
            "## Outcome",
            f"- {outcome or '현재 local 상태와 남은 release step을 적는다.'}",
            "",
            "## Delivery Lifecycle",
            f"- {lifecycle_line}",
            "",
            "## Promoted Rule Or Rejection",
            f"- {promoted_rule or 'durable rule로 승격할 것인지, 기각할 것인지 적는다.'}",
            "",
        ]
    )
    return "\n".join(sections)


def _git_output(repo_root: str, args: list[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return ""
    return str(result.stdout or "").strip()


def _current_head_sha(repo_root: Optional[str]) -> str:
    if not repo_root:
        return ""
    return _git_output(repo_root, ["rev-parse", "HEAD"])


def _default_sources(
    *,
    extra_sources: list[str],
    changed_paths: list[str],
    gate_evaluation: Optional[GateEvaluation],
) -> list[str]:
    from_gate = [_repo_source(path) for path in (gate_evaluation.required_docs if gate_evaluation else [])]
    if from_gate:
        return _merge_lists(extra_sources, from_gate)
    if changed_paths:
        return _merge_lists(extra_sources, [_repo_source(path) for path in changed_paths[:3]])
    return _merge_lists(extra_sources, ["current_focus.md"])


def _delivery_rank(status: str) -> int:
    return DELIVERY_STATUS_ORDER.get(str(status or "").strip(), -1)


def run_closeout_open(
    *,
    target: str,
    repo_root: Optional[str],
    config_path: Optional[str],
    note: Optional[str],
    slug: Optional[str],
    title: str,
    problem: str,
    hypothesis: str,
    change: str,
    evidence: str,
    outcome: str,
    promoted_rule: str,
    delivery_status: str,
    deployment_status: str,
    migration_status: str,
    paths: list[str],
    sources: list[str],
) -> tuple[int, str]:
    if delivery_status not in VALID_DELIVERY_STATUSES:
        return 1, f"유효하지 않은 delivery_status 입니다: {delivery_status}"
    if deployment_status not in VALID_DEPLOYMENT_STATUSES:
        return 1, f"유효하지 않은 deployment_status 입니다: {deployment_status}"
    if migration_status not in VALID_MIGRATION_STATUSES:
        return 1, f"유효하지 않은 migration_status 입니다: {migration_status}"

    target_root = Path(target).expanduser().resolve()
    if not target_root.exists():
        return 1, f"knowledge wiki root 가 없습니다: {target_root.as_posix()}"

    changed_paths = _normalized_list(paths)
    config = _load_optional_project_config(repo_root=repo_root, config_path=config_path)
    gate_evaluation: Optional[GateEvaluation] = None
    if config and changed_paths:
        gate_evaluation = evaluate_gate(config=config, paths=changed_paths)

    try:
        note_path, relative_path = _resolve_note_path(target_root, note=note, title=title, slug=slug)
    except ValueError as exc:
        return 1, str(exc)

    existing_text = read_text(note_path)
    existed_before = note_path.exists()
    existing_metadata, body = split_frontmatter(existing_text)
    existing_kind = str(existing_metadata.get("kind", "")).strip()
    if existing_kind and existing_kind != "experiment":
        return 1, f"{relative_path} 는 experiment note가 아닙니다."

    lifecycle_line = (
        f"{_now_iso()} closeout opened "
        f"(delivery={delivery_status}, deployment={deployment_status}, migration={migration_status})"
    )
    if body.strip():
        body = _append_bullets(body, "## Problem", [problem] if problem else [])
        body = _append_bullets(body, "## Hypothesis", [hypothesis] if hypothesis else [])
        body = _append_bullets(body, "## Change", [change] if change else [])
        body = _append_bullets(body, "## Evidence", [evidence] if evidence else [])
        body = _append_bullets(body, "## Outcome", [outcome] if outcome else [])
        body = _append_bullets(body, "## Promoted Rule Or Rejection", [promoted_rule] if promoted_rule else [])
        body = _append_bullets(body, "## Delivery Lifecycle", [lifecycle_line])
    else:
        body = _build_new_body(
            title=title,
            problem=problem,
            hypothesis=hypothesis,
            change=change,
            evidence=evidence,
            outcome=outcome,
            promoted_rule=promoted_rule,
            lifecycle_line=lifecycle_line,
            changed_paths=changed_paths,
            gate_evaluation=gate_evaluation,
        )

    metadata = dict(existing_metadata)
    metadata["kind"] = "experiment"
    metadata["status"] = str(metadata.get("status", "")).strip() or "active"
    metadata["delivery_status"] = delivery_status
    metadata["deployment_status"] = deployment_status
    metadata["migration_status"] = migration_status
    metadata["last_confirmed_at"] = _today_iso()
    metadata["delivery_updated_at"] = _now_iso()
    metadata["sources"] = _merge_lists(
        metadata_list(metadata.get("sources")),
        _default_sources(extra_sources=_merge_lists(sources), changed_paths=changed_paths, gate_evaluation=gate_evaluation),
    )
    metadata["change_paths"] = _merge_lists(metadata_list(metadata.get("change_paths")), changed_paths)
    if gate_evaluation:
        metadata["runtime_rule_ids"] = _merge_lists(
            metadata_list(metadata.get("runtime_rule_ids")),
            gate_evaluation.active_rule_ids,
        )
        metadata["required_runtime_docs"] = _merge_lists(
            metadata_list(metadata.get("required_runtime_docs")),
            [_repo_source(path) for path in gate_evaluation.required_docs],
        )

    note_path.parent.mkdir(parents=True, exist_ok=True)
    note_path.write_text(compose_note(body, _ordered_metadata(metadata)), encoding="utf-8")

    lines = [
        "closeout open",
        f"- target: {target_root.as_posix()}",
        f"- note: {relative_path}",
        f"- action: {'updated' if existed_before else 'created'}",
        f"- delivery_status: {delivery_status}",
        f"- deployment_status: {deployment_status}",
        f"- migration_status: {migration_status}",
        f"- change_paths: {len(metadata_list(metadata.get('change_paths')))}",
    ]
    if gate_evaluation:
        lines.append(f"- runtime_candidates: {len(gate_evaluation.candidate_paths)}")
        lines.append(f"- matched_runtime_rules: {len(gate_evaluation.active_rule_ids)}")
        if gate_evaluation.active_rule_ids:
            lines.append("  - " + ", ".join(gate_evaluation.active_rule_ids))
        lines.append(f"- runtime_gate_status: {'clean' if gate_evaluation.ok else 'blocked'}")
        if gate_evaluation.missing_docs:
            lines.append("- missing_runtime_docs:")
            lines.extend(f"  - {path}" for path in gate_evaluation.missing_docs)
    else:
        lines.append("- runtime_gate_status: skipped (project config not resolved or no paths)")
    return 0, "\n".join(lines)


def run_closeout_mark(
    *,
    target: str,
    note: Optional[str],
    repo_root: Optional[str],
    delivery_status: Optional[str],
    deployment_status: Optional[str],
    migration_status: Optional[str],
    commit: Optional[str],
    push_ref: Optional[str],
    deployment: Optional[str],
    migration: Optional[str],
    message: Optional[str],
    paths: list[str],
) -> tuple[int, str]:
    if delivery_status and delivery_status not in VALID_DELIVERY_STATUSES:
        return 1, f"유효하지 않은 delivery_status 입니다: {delivery_status}"
    if deployment_status and deployment_status not in VALID_DEPLOYMENT_STATUSES:
        return 1, f"유효하지 않은 deployment_status 입니다: {deployment_status}"
    if migration_status and migration_status not in VALID_MIGRATION_STATUSES:
        return 1, f"유효하지 않은 migration_status 입니다: {migration_status}"

    target_root = Path(target).expanduser().resolve()
    if not target_root.exists():
        return 1, f"knowledge wiki root 가 없습니다: {target_root.as_posix()}"

    changed_paths = _normalized_list(paths)
    targets: list[str] = []
    if str(note or "").strip():
        try:
            _, relative_path = _resolve_note_path(target_root, note=note, title="", slug=None)
        except ValueError as exc:
            return 1, str(exc)
        note_path = (target_root / relative_path).resolve()
        if not note_path.exists():
            return 1, f"closeout note 가 없습니다: {relative_path}"
        targets = [relative_path]
    else:
        if not changed_paths:
            return 1, "closeout mark 에는 --note 또는 --paths 가 필요합니다."
        matches = _collect_matches(target_root=target_root, note=None, paths=changed_paths)
        if not matches:
            return 1, "현재 변경과 연결된 closeout note가 없습니다. 먼저 `rmem closeout open`으로 기록을 남기세요."
        targets = [match.relative_path for match in matches]

    outputs: list[str] = []
    resolved_commit = str(commit or "").strip()
    if resolved_commit.upper() == "HEAD":
        resolved_commit = _current_head_sha(repo_root)
    if not resolved_commit and delivery_status in {"committed", "pushed"}:
        resolved_commit = _current_head_sha(repo_root)

    for relative_path in targets:
        note_path = (target_root / relative_path).resolve()
        existing_text = read_text(note_path)
        metadata, body = split_frontmatter(existing_text)
        existing_kind = str(metadata.get("kind", "")).strip()
        if existing_kind and existing_kind != "experiment":
            return 1, f"{relative_path} 는 experiment note가 아닙니다."

        now_iso = _now_iso()
        metadata["kind"] = "experiment"
        metadata["status"] = str(metadata.get("status", "")).strip() or "active"
        metadata["last_confirmed_at"] = _today_iso()

        lifecycle_entries: list[str] = []
        if delivery_status:
            metadata["delivery_status"] = delivery_status
            metadata["delivery_updated_at"] = now_iso
            detail = f"{now_iso} delivery_status -> {delivery_status}"
            if resolved_commit:
                detail += f" (commit: {resolved_commit})"
            lifecycle_entries.append(detail)

        if deployment_status:
            metadata["deployment_status"] = deployment_status
            detail = f"{now_iso} deployment_status -> {deployment_status}"
            if deployment:
                detail += f" (deployment: {deployment})"
            lifecycle_entries.append(detail)

        if migration_status:
            metadata["migration_status"] = migration_status
            detail = f"{now_iso} migration_status -> {migration_status}"
            if migration:
                detail += f" (migration: {migration})"
            lifecycle_entries.append(detail)

        if message:
            lifecycle_entries.append(f"{now_iso} note: {message.strip()}")

        if resolved_commit:
            metadata["commits"] = _merge_lists(metadata_list(metadata.get("commits")), [resolved_commit])
        if push_ref:
            metadata["pushes"] = _merge_lists(metadata_list(metadata.get("pushes")), [push_ref.strip()])
        if deployment:
            metadata["deployments"] = _merge_lists(metadata_list(metadata.get("deployments")), [deployment.strip()])
        if migration:
            metadata["migrations"] = _merge_lists(metadata_list(metadata.get("migrations")), [migration.strip()])

        if changed_paths:
            metadata["change_paths"] = _merge_lists(metadata_list(metadata.get("change_paths")), changed_paths)

        title_line = next(
            (line.strip().lstrip("#").strip() for line in body.splitlines() if line.lstrip().startswith("#")),
            note_path.stem,
        )
        if not body.strip():
            body = _build_new_body(
                title=title_line,
                problem="무엇을 알아냈는지 적는다.",
                hypothesis="왜 이 change가 필요했는지 적는다.",
                change="실제로 바꾼 것과 확인한 것을 적는다.",
                evidence="로그, 테스트, UI observation 같은 근거를 적는다.",
                outcome="현재 local 상태와 남은 release step을 적는다.",
                promoted_rule="durable rule로 승격할 것인지, 기각할 것인지 적는다.",
                lifecycle_line=lifecycle_entries[0] if lifecycle_entries else f"{now_iso} closeout note touched",
                changed_paths=changed_paths,
                gate_evaluation=None,
            )
            if len(lifecycle_entries) > 1:
                body = _append_bullets(body, "## Delivery Lifecycle", lifecycle_entries[1:])
        else:
            body = _append_bullets(body, "## Delivery Lifecycle", lifecycle_entries or [f"{now_iso} closeout note touched"])

        note_path.write_text(compose_note(body, _ordered_metadata(metadata)), encoding="utf-8")

        lines = [
            f"- note: {relative_path}",
            f"  delivery_status: {str(metadata.get('delivery_status', '')).strip() or '-'}",
            f"  deployment_status: {str(metadata.get('deployment_status', '')).strip() or '-'}",
            f"  migration_status: {str(metadata.get('migration_status', '')).strip() or '-'}",
        ]
        if resolved_commit:
            lines.append(f"  commit: {resolved_commit}")
        if push_ref:
            lines.append(f"  push_ref: {push_ref.strip()}")
        if deployment:
            lines.append(f"  deployment: {deployment.strip()}")
        if migration:
            lines.append(f"  migration: {migration.strip()}")
        outputs.extend(lines)

    header = [
        "closeout mark",
        f"- target: {target_root.as_posix()}",
        f"- marked_notes: {len(targets)}",
    ]
    return 0, "\n".join(header + outputs)


def _collect_matches(
    *,
    target_root: Path,
    note: Optional[str],
    paths: list[str],
) -> list[CloseoutMatch]:
    notes = collect_knowledge_notes(target_root)
    changed_paths = set(_normalized_list(paths))
    normalized_note = ""
    if note:
        try:
            _, normalized_note = _resolve_note_path(target_root, note=note, title="", slug=None)
        except ValueError:
            normalized_note = normalize_path(note.strip())

    matches: list[CloseoutMatch] = []
    for knowledge_note in notes.values():
        if knowledge_note.kind != "experiment":
            continue
        if knowledge_note.status in {"superseded", "deprecated"}:
            continue
        if normalized_note and knowledge_note.relative_path != normalized_note:
            continue

        note_paths = _normalized_list(metadata_list(knowledge_note.metadata.get("change_paths")))
        overlap = sorted(changed_paths & set(note_paths))
        if normalized_note or overlap:
            matches.append(
                CloseoutMatch(
                    relative_path=knowledge_note.relative_path,
                    delivery_status=str(knowledge_note.metadata.get("delivery_status", "")).strip() or "not_started",
                    deployment_status=str(knowledge_note.metadata.get("deployment_status", "")).strip() or "unknown",
                    migration_status=str(knowledge_note.metadata.get("migration_status", "")).strip() or "unknown",
                    matching_paths=overlap,
                )
            )
    return matches


def run_closeout_check(
    *,
    target: str,
    note: Optional[str],
    paths: list[str],
    require_delivery_status: Optional[str],
    output_format: str,
) -> tuple[int, str]:
    if require_delivery_status and require_delivery_status not in CHECKABLE_DELIVERY_STATUSES:
        return 1, f"유효하지 않은 require_delivery_status 입니다: {require_delivery_status}"

    target_root = Path(target).expanduser().resolve()
    if not target_root.exists():
        return 1, f"knowledge wiki root 가 없습니다: {target_root.as_posix()}"

    if not note and not paths:
        return 1, "closeout check 에는 --note 또는 --paths 가 필요합니다."

    matches = _collect_matches(target_root=target_root, note=note, paths=paths)
    eligible = matches
    if require_delivery_status:
        min_rank = _delivery_rank(require_delivery_status)
        eligible = [match for match in matches if _delivery_rank(match.delivery_status) >= min_rank]

    if output_format == "hook":
        if not matches:
            return (
                1,
                "closeout check 실패: 현재 변경과 연결된 experiment closeout note가 없습니다. "
                "먼저 `rmem closeout open`으로 기록을 남기세요.",
            )
        if require_delivery_status and not eligible:
            return (
                1,
                f"closeout check 실패: 매칭 note는 있지만 delivery_status 가 `{require_delivery_status}` 이상이 아닙니다.",
            )
        return 0, "closeout check clean"

    lines = [
        "closeout check",
        f"- target: {target_root.as_posix()}",
        f"- matched_notes: {len(matches)}",
    ]
    if note:
        lines.append(f"- note_filter: {normalize_path(note)}")
    if paths:
        lines.append(f"- changed_paths: {len(_normalized_list(paths))}")
    if require_delivery_status:
        lines.append(f"- require_delivery_status: {require_delivery_status}")

    if matches:
        lines.append("- matches:")
        for match in matches:
            lines.append(f"  - {match.relative_path}")
            lines.append(f"    delivery_status: {match.delivery_status}")
            lines.append(f"    deployment_status: {match.deployment_status}")
            lines.append(f"    migration_status: {match.migration_status}")
            if match.matching_paths:
                lines.append(f"    overlap: {_format_inline_paths(match.matching_paths)}")

    if not matches:
        lines.append("- status: blocked")
        lines.append(
            "- reason: 현재 변경과 연결된 experiment closeout note가 없습니다. "
            "먼저 `rmem closeout open`으로 기록을 남기세요."
        )
        return 1, "\n".join(lines)

    if require_delivery_status and not eligible:
        lines.append("- status: blocked")
        lines.append(
            f"- reason: 매칭 note는 있지만 delivery_status 가 `{require_delivery_status}` 이상이 아닙니다."
        )
        return 1, "\n".join(lines)

    lines.append("- status: clean")
    return 0, "\n".join(lines)
