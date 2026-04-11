from __future__ import annotations

from datetime import date

from runtime_memory_kit.knowledge_notes import DURABLE_KINDS, KnowledgeNote, compose_note, metadata_list, read_text
from runtime_memory_kit.knowledge_targets import resolve_knowledge_target


METADATA_ORDER = ("kind", "status", "last_confirmed_at", "sources", "superseded_by")


def _ordered_metadata(metadata: dict[str, object]) -> dict[str, object]:
    ordered: dict[str, object] = {}
    for key in METADATA_ORDER:
        value = metadata.get(key)
        if value:
            ordered[key] = value
    for key, value in metadata.items():
        if key not in ordered and value:
            ordered[key] = value
    return ordered


def _fallback_sources(note: KnowledgeNote) -> list[str]:
    if note.kind == "decision":
        return ["current_focus.md", "log.md"]
    if note.kind == "experiment":
        return ["log.md", "current_focus.md"]
    return ["current_focus.md"]


def _inferred_sources(note: KnowledgeNote) -> list[str]:
    candidates: list[str] = []
    candidates.extend(note.source_refs)
    candidates.extend(note.outbound_links)
    if not candidates:
        candidates.extend(_fallback_sources(note))

    seen: set[str] = set()
    ordered: list[str] = []
    for candidate in candidates:
        clean = str(candidate).strip()
        if not clean or clean in seen:
            continue
        seen.add(clean)
        ordered.append(clean)
    return ordered[:8]


def run_knowledge_sync_metadata(
    *,
    target: str,
    repo_root: str | None = None,
    config_path: str | None = None,
    force: bool = False,
) -> tuple[int, str]:
    resolution = resolve_knowledge_target(target, repo_root=repo_root, config_path=config_path)
    target_root = resolution.target_root
    if not target_root.exists():
        return 1, f"knowledge wiki root 가 없습니다: {target_root.as_posix()}"

    from runtime_memory_kit.knowledge_notes import collect_knowledge_notes

    today = date.today().isoformat()
    notes = collect_knowledge_notes(target_root)
    updated: list[str] = []
    skipped: list[str] = []

    for note in notes.values():
        if note.kind not in DURABLE_KINDS:
            continue

        metadata = dict(note.metadata)
        if metadata and not force:
            missing_required = (
                not metadata.get("kind")
                or not metadata.get("status")
                or not metadata.get("last_confirmed_at")
                or not metadata_list(metadata.get("sources"))
            )
            if not missing_required:
                skipped.append(note.relative_path)
                continue

        metadata["kind"] = note.kind
        metadata["status"] = str(metadata.get("status") or "active").strip().lower()
        metadata["last_confirmed_at"] = str(metadata.get("last_confirmed_at") or today).strip()

        existing_sources = metadata_list(metadata.get("sources"))
        if force or not existing_sources:
            metadata["sources"] = _inferred_sources(note)
        else:
            metadata["sources"] = existing_sources

        if metadata.get("status") != "superseded":
            metadata.pop("superseded_by", None)

        new_content = compose_note(note.body, _ordered_metadata(metadata))
        current_content = read_text(note.path)
        if current_content == new_content:
            skipped.append(note.relative_path)
            continue
        note.path.write_text(new_content, encoding="utf-8")
        updated.append(note.relative_path)

    lines = [
        "knowledge metadata sync",
        f"- target: {target_root.as_posix()}",
        f"- updated: {len(updated)}",
    ]
    lines.extend(f"  - {path}" for path in updated)
    lines.append(f"- skipped: {len(skipped)}")
    lines.extend(f"  - {path}" for path in skipped[:20])
    if len(skipped) > 20:
        lines.append(f"  - ... ({len(skipped) - 20} more)")
    lines.append("- status: clean")
    return 0, "\n".join(lines)
