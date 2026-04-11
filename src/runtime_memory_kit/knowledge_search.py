from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from runtime_memory_kit.common import normalize_path
from runtime_memory_kit.knowledge_notes import (
    KnowledgeNote,
    collect_knowledge_notes,
    metadata_list,
    parse_iso_date,
    read_text,
)
from runtime_memory_kit.knowledge_targets import resolve_knowledge_target


RAW_SEARCH_IGNORE = {"README.md", "SOURCE_TEMPLATE.md"}


@dataclass
class SearchHit:
    relative_path: str
    kind: str
    score: int
    status: str
    last_confirmed_at: str
    title: str
    snippet: str


def _normalize_query_terms(query: str) -> list[str]:
    return [term.strip().lower() for term in re.split(r"\s+", query) if term.strip()]


def _collect_priority_refs(notes: dict[str, KnowledgeNote], relative_path: str) -> set[str]:
    note = notes.get(relative_path)
    if not note:
        return set()
    return set(note.outbound_links)


def _infer_raw_root(target_root: Path, raw_root: Optional[str]) -> Optional[Path]:
    if raw_root:
        root = Path(raw_root).expanduser()
        return root.resolve()

    repo_candidate = target_root.parent.parent / "raw"
    if (target_root / "current_focus.md").exists() and repo_candidate.exists():
        return repo_candidate.resolve()

    sibling_candidate = target_root.parent / "raw"
    if sibling_candidate.exists():
        return sibling_candidate.resolve()
    return None


def _searchable_text(note: KnowledgeNote) -> str:
    parts = [note.title, *note.headings, note.body]
    metadata_bits = []
    for key in (
        "sources",
        "superseded_by",
        "related_experiments",
        "related_decisions",
        "delivery_status",
        "deployment_status",
        "migration_status",
        "change_paths",
        "runtime_rule_ids",
        "required_runtime_docs",
        "commits",
        "pushes",
        "deployments",
        "migrations",
    ):
        metadata_bits.extend(metadata_list(note.metadata.get(key)))
    parts.extend(metadata_bits)
    return "\n".join(parts).lower()


def _count_occurrences(text: str, query: str) -> int:
    return text.lower().count(query.lower())


def _score_note(
    note: KnowledgeNote,
    *,
    query: str,
    terms: list[str],
    current_focus_refs: set[str],
    index_refs: set[str],
) -> int:
    title = note.title.lower()
    headings = "\n".join(note.headings).lower()
    body = note.body.lower()
    relative = note.relative_path.lower()
    combined = _searchable_text(note)

    score = 0
    if query.lower() in title:
        score += 30
    if query.lower() in headings:
        score += 18
    if query.lower() in combined:
        score += 8

    for term in terms:
        score += relative.count(term) * 10
        score += title.count(term) * 12
        score += headings.count(term) * 6
        score += min(body.count(term), 8) * 2

    if note.relative_path in current_focus_refs:
        score += 8
    if note.relative_path in index_refs:
        score += 5

    if note.status == "active":
        score += 6
    elif note.status == "open":
        score += 3
    elif note.status in {"superseded", "deprecated"}:
        score -= 4

    if note.kind == "decision":
        score += 2
    if note.kind == "area":
        score += 1
    if note.kind == "log":
        score -= 4

    return score


def _trim_snippet(text: str, query: str, terms: list[str]) -> str:
    collapsed = " ".join(text.split())
    lowered = collapsed.lower()
    pivot = -1
    if query.lower() in lowered:
        pivot = lowered.index(query.lower())
    else:
        for term in terms:
            if term in lowered:
                pivot = lowered.index(term)
                break
    if pivot < 0:
        return collapsed[:140].strip()
    start = max(0, pivot - 48)
    end = min(len(collapsed), pivot + 92)
    snippet = collapsed[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(collapsed):
        snippet = snippet + "..."
    return snippet


def _build_search_hit(note: KnowledgeNote, score: int, query: str, terms: list[str]) -> SearchHit:
    return SearchHit(
        relative_path=note.relative_path,
        kind=note.kind,
        score=score,
        status=note.status or "-",
        last_confirmed_at=note.last_confirmed_at or "-",
        title=note.title,
        snippet=_trim_snippet(note.body, query, terms),
    )


def _raw_hits(raw_root: Path, query: str, terms: list[str], limit: int) -> list[SearchHit]:
    source_root = raw_root / "sources"
    if not source_root.exists():
        return []

    hits: list[SearchHit] = []
    for path in sorted(source_root.rglob("*.md")):
        if path.name in RAW_SEARCH_IGNORE:
            continue
        text = read_text(path)
        lowered = text.lower()
        score = 0
        if query.lower() in lowered:
            score += 10
        for term in terms:
            score += path.name.lower().count(term) * 8
            score += min(lowered.count(term), 8) * 2
        if score <= 0:
            continue
        relative_path = normalize_path(path.relative_to(raw_root).as_posix())
        hits.append(
            SearchHit(
                relative_path=relative_path,
                kind="raw_source",
                score=score,
                status="-",
                last_confirmed_at="-",
                title=path.stem,
                snippet=_trim_snippet(text, query, terms),
            )
        )

    hits.sort(key=lambda item: (-item.score, item.relative_path))
    return hits[:limit]


def run_knowledge_search(
    *,
    target: str,
    query: str,
    kind: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 10,
    include_raw: bool = False,
    raw_root: Optional[str] = None,
    repo_root: Optional[str] = None,
    config_path: Optional[str] = None,
) -> tuple[int, str]:
    if not query.strip():
        return 1, "query 가 비어 있습니다."

    target_root = resolve_knowledge_target(target, repo_root=repo_root, config_path=config_path).target_root
    if not target_root.exists():
        return 1, f"knowledge wiki root 가 없습니다: {target_root.as_posix()}"

    terms = _normalize_query_terms(query)
    notes = collect_knowledge_notes(target_root)
    current_focus_refs = _collect_priority_refs(notes, "current_focus.md")
    index_refs = _collect_priority_refs(notes, "index.md")

    hits: list[SearchHit] = []
    for note in notes.values():
        if kind and note.kind != kind:
            continue
        if status and note.status != status:
            continue
        score = _score_note(
            note,
            query=query,
            terms=terms,
            current_focus_refs=current_focus_refs,
            index_refs=index_refs,
        )
        if score <= 0:
            continue
        hits.append(_build_search_hit(note, score, query, terms))

    inferred_raw_root = _infer_raw_root(target_root, raw_root)
    if include_raw and inferred_raw_root and inferred_raw_root.exists():
        hits.extend(_raw_hits(inferred_raw_root, query, terms, limit))

    hits.sort(key=lambda item: (-item.score, item.relative_path))
    hits = hits[:limit]

    lines = [
        "knowledge search",
        f"- target: {target_root.as_posix()}",
        f"- query: {query}",
        f"- limit: {limit}",
    ]
    if kind:
        lines.append(f"- kind_filter: {kind}")
    if status:
        lines.append(f"- status_filter: {status}")
    if include_raw:
        lines.append(f"- raw_root: {(inferred_raw_root.as_posix() if inferred_raw_root else 'not found')}")

    if not hits:
        lines.append("- hits: 0")
        lines.append("- status: no_match")
        return 0, "\n".join(lines)

    lines.append(f"- hits: {len(hits)}")
    for index, hit in enumerate(hits, start=1):
        lines.append(f"{index}. {hit.relative_path}")
        lines.append(f"   - kind: {hit.kind}")
        lines.append(f"   - score: {hit.score}")
        lines.append(f"   - status: {hit.status}")
        lines.append(f"   - last_confirmed_at: {hit.last_confirmed_at}")
        lines.append(f"   - title: {hit.title}")
        lines.append(f"   - snippet: {hit.snippet}")
    lines.append("- status: ok")
    return 0, "\n".join(lines)
