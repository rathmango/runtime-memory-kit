from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, datetime
from importlib.resources import files
from pathlib import Path
from typing import Iterable, Optional

from runtime_memory_kit.common import normalize_path, unique_messages
from runtime_memory_kit.config import ProjectConfig, load_project_config
from runtime_memory_kit.discover import discover_repo_surfaces
from runtime_memory_kit.init_project import InitResult, copy_knowledge_wiki_assets
from runtime_memory_kit.knowledge_notes import compose_note, split_frontmatter


ASSET_ROOT = files("runtime_memory_kit") / "assets" / "knowledge_wiki"

TEXT_SIGNAL_SUFFIXES = {
    ".md",
    ".txt",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
    ".ini",
    ".env",
    ".rules",
    ".mdc",
}
TEXT_SIGNAL_IGNORE_PARTS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".next",
    "vendor",
}
TEXT_SIGNAL_LIMIT = 120

WEB_SURFACE_TYPES = {
    "next_page",
    "ui_shell",
    "web_runtime",
    "ui_component",
    "order_entry_ui",
}
API_SURFACE_TYPES = {
    "api_surface",
}
WORKER_SURFACE_TYPES = {
    "worker_runtime",
}
CLI_SURFACE_TYPES = {
    "ops_entrypoint",
    "ops_surface",
    "ops_bootstrap",
}

SECONDARY_TOKENS = (
    "admin",
    "debug",
    "lab",
    "playground",
    "sandbox",
    "storybook",
    "internal",
    "devtool",
    "backoffice",
)


@dataclass
class Proposal:
    value: str
    confidence: str
    reasons: list[str]


@dataclass
class EntryCandidate:
    path: str
    kind: str
    score: int
    reason: str
    secondary: bool = False


@dataclass
class PrimaryFlowProposal:
    summary: str
    confidence: str
    reasons: list[str]
    selected_paths: list[str]
    secondary_paths: list[str]


@dataclass
class Assessment:
    knowledge_root: Proposal
    top_level_canon: Proposal
    agent_stack: Proposal
    primary_flow: PrimaryFlowProposal
    questions: list[str]


@dataclass
class SeedResult:
    created: list[str]
    overwritten: list[str]
    skipped: list[str]


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def _asset_text(relative_path: str) -> str:
    return (ASSET_ROOT / normalize_path(relative_path)).read_text(encoding="utf-8")


def _is_within(base: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(base.resolve())
    except ValueError:
        return False
    return True


def _repo_doc_ref(repo_root: Path, note_path: Path, repo_relative: str) -> str:
    target = repo_root / normalize_path(repo_relative)
    if _is_within(repo_root, note_path):
        relative = normalize_path(os.path.relpath(target, note_path.parent))
        return f"`{relative}`"
    return f"repo `{normalize_path(repo_relative)}`"


def _iter_signal_files(repo_root: Path) -> Iterable[Path]:
    yielded = 0
    queue: list[Path] = []
    for root_name in ("README.md", "README", "README.txt"):
        candidate = repo_root / root_name
        if candidate.exists() and candidate.is_file():
            queue.append(candidate)

    docs_root = repo_root / "docs"
    if docs_root.exists():
        queue.extend(sorted(path for path in docs_root.rglob("*") if path.is_file()))

    for path in sorted(repo_root.iterdir()):
        if not path.is_file():
            continue
        if path in queue:
            continue
        queue.append(path)

    seen: set[str] = set()
    for path in queue:
        normalized = normalize_path(path.as_posix())
        if normalized in seen:
            continue
        seen.add(normalized)
        if any(part in TEXT_SIGNAL_IGNORE_PARTS for part in path.parts):
            continue
        suffix = path.suffix.lower()
        if suffix not in TEXT_SIGNAL_SUFFIXES and not path.name.lower().startswith("readme"):
            continue
        yielded += 1
        yield path
        if yielded >= TEXT_SIGNAL_LIMIT:
            return


def _scan_text_signals(repo_root: Path) -> list[str]:
    hits: list[str] = []
    keywords = {
        "obsidian": "repo files mention Obsidian.",
        "shared vault": "repo files mention a shared vault.",
        "shared wiki": "repo files mention a shared wiki.",
        "icloud~md~obsidian": "repo files reference an iCloud Obsidian vault path.",
        "obsidian_": "repo files reference an OBSIDIAN_* env or setting.",
        "project_wiki": "repo files mention a project wiki root or slug.",
        "wiki root": "repo files mention a wiki root.",
        "vault": "repo files mention a vault path.",
    }

    for path in _iter_signal_files(repo_root):
        text = _read_text(path).lower()
        if not text:
            continue
        for needle, message in keywords.items():
            if needle in text:
                relative = normalize_path(path.relative_to(repo_root).as_posix())
                hits.append(f"{message} (`{relative}`)")
    return unique_messages(hits)


def _maybe_load_config(repo_root: Path) -> Optional[ProjectConfig]:
    try:
        return load_project_config(repo_root=repo_root.as_posix())
    except ValueError:
        return None


def _is_secondary_path(path: str) -> bool:
    lowered = normalize_path(path).lower()
    return any(token in lowered for token in SECONDARY_TOKENS)


def _classify_candidate(path: str, surface_type: str = "") -> Optional[EntryCandidate]:
    normalized = normalize_path(path)
    lowered = normalized.lower()
    name = Path(normalized).name.lower()
    secondary = _is_secondary_path(normalized)

    if surface_type in WEB_SURFACE_TYPES or name in {"page.tsx", "page.jsx", "app.tsx", "app.jsx", "index.tsx", "index.jsx"}:
        score = 90 if name.startswith("page.") or name.startswith("app.") else 78
        if "components/" in lowered:
            score -= 10
        if secondary:
            score -= 25
        return EntryCandidate(normalized, "web", score, f"web-like entry `{normalized}`", secondary=secondary)

    if surface_type in API_SURFACE_TYPES or (
        name in {"main.py", "app.py", "server.py", "server.ts", "server.js"}
        and any(token in lowered for token in ("/api/", "/backend/", "/server", "fastapi", "/app/"))
    ):
        score = 88 if name == "main.py" and "/api/" in lowered else 80
        if secondary:
            score -= 20
        return EntryCandidate(normalized, "api", score, f"api-like entry `{normalized}`", secondary=secondary)

    if surface_type in WORKER_SURFACE_TYPES or any(
        token in lowered for token in ("/worker", "run_worker", "/queue", "consumer", "/jobs", "/automation/")
    ):
        score = 82 if "worker" in name or "run_worker" in name else 72
        if secondary:
            score -= 15
        return EntryCandidate(normalized, "worker", score, f"worker-like entry `{normalized}`", secondary=secondary)

    if surface_type in CLI_SURFACE_TYPES or (
        normalized.startswith("tools/") or normalized.startswith("scripts/")
    ) and any(token in name for token in ("run_", "cli", "serve", "dev", "start")):
        score = 58 if normalized.startswith("tools/") else 52
        if secondary:
            score -= 10
        return EntryCandidate(normalized, "cli", score, f"ops/cli entry `{normalized}`", secondary=secondary)

    if secondary and any(
        token in lowered for token in ("/web/", "/src/app/", "/pages/", "/api/", "/tools/", "/scripts/")
    ):
        return EntryCandidate(normalized, "secondary", 35, f"secondary/admin/debug candidate `{normalized}`", secondary=True)

    return None


def _fallback_candidates(repo_root: Path) -> list[EntryCandidate]:
    patterns = (
        "**/page.tsx",
        "**/page.jsx",
        "**/App.tsx",
        "**/App.jsx",
        "**/index.tsx",
        "**/index.jsx",
        "**/api/main.py",
        "**/main.py",
        "**/server.py",
        "**/server.ts",
        "**/worker.py",
        "**/run_worker.py",
        "**/*queue*.py",
        "**/*consumer*.py",
        "**/*jobs*.py",
    )
    ignore_substrings = ("/node_modules/", "/.venv/", "/dist/", "/build/", "/.next/")

    candidates: list[EntryCandidate] = []
    seen: set[str] = set()
    for pattern in patterns:
        for path in sorted(repo_root.glob(pattern)):
            if not path.is_file():
                continue
            relative = normalize_path(path.relative_to(repo_root).as_posix())
            if any(token in f"/{relative}/" for token in ignore_substrings):
                continue
            if relative in seen:
                continue
            seen.add(relative)
            candidate = _classify_candidate(relative)
            if candidate:
                candidates.append(candidate)
    return candidates


def _collect_candidates(repo_root: Path, config: Optional[ProjectConfig]) -> list[EntryCandidate]:
    candidates: list[EntryCandidate] = []
    seen: set[str] = set()

    if config is not None:
        try:
            surfaces, _, _ = discover_repo_surfaces(config)
        except ValueError:
            surfaces = []
        for surface in surfaces:
            path = str(surface.get("path", ""))
            surface_type = str(surface.get("surface_type", ""))
            if not path:
                continue
            candidate = _classify_candidate(path, surface_type=surface_type)
            if candidate and candidate.path not in seen:
                seen.add(candidate.path)
                candidates.append(candidate)

    if not candidates:
        for candidate in _fallback_candidates(repo_root):
            if candidate.path in seen:
                continue
            seen.add(candidate.path)
            candidates.append(candidate)

    return sorted(candidates, key=lambda item: (-item.score, item.path))


def _best_candidate(candidates: list[EntryCandidate], kind: str) -> Optional[EntryCandidate]:
    for candidate in candidates:
        if candidate.kind == kind:
            return candidate
    return None


def _infer_primary_flow(repo_root: Path, config: Optional[ProjectConfig]) -> tuple[PrimaryFlowProposal, list[str]]:
    candidates = _collect_candidates(repo_root, config)
    web = _best_candidate(candidates, "web")
    api = _best_candidate(candidates, "api")
    worker = _best_candidate(candidates, "worker")
    cli = _best_candidate(candidates, "cli")
    secondary = [candidate.path for candidate in candidates if candidate.secondary][:5]

    segments: list[str] = []
    selected_paths: list[str] = []
    reasons: list[str] = []

    if web:
        segments.append(f"web surface `{web.path}`")
        selected_paths.append(web.path)
        reasons.append(web.reason)
    if api:
        segments.append(f"api entry `{api.path}`")
        selected_paths.append(api.path)
        reasons.append(api.reason)
    if worker:
        segments.append(f"background worker `{worker.path}`")
        selected_paths.append(worker.path)
        reasons.append(worker.reason)
    elif cli and not segments:
        segments.append(f"cli/ops entry `{cli.path}`")
        selected_paths.append(cli.path)
        reasons.append(cli.reason)

    if not segments and cli:
        segments.append(f"cli/ops entry `{cli.path}`")
        selected_paths.append(cli.path)
        reasons.append(cli.reason)

    if segments:
        summary = " -> ".join(segments)
        if len(selected_paths) >= 2:
            confidence = "high" if any(candidate and candidate.score >= 85 for candidate in (web, api, worker)) else "medium"
        else:
            confidence = "medium"
    else:
        summary = "No high-confidence primary flow was detected yet."
        confidence = "low"
        reasons.append("No strong web/api/worker entry candidate was detected from current repo files.")

    questions: list[str] = []
    if confidence != "high":
        questions.append(
            "Which user/operator path is the true primary flow right now? Confirm the proposed flow before treating it as canon."
        )
    if secondary:
        questions.append(
            "Should any detected admin/debug/lab surface stay secondary, or is one of them actually the primary flow?"
        )

    return (
        PrimaryFlowProposal(
            summary=summary,
            confidence=confidence,
            reasons=unique_messages(reasons),
            selected_paths=selected_paths,
            secondary_paths=secondary,
        ),
        unique_messages(questions),
    )


def _infer_knowledge_root(repo_root: Path, target_root: Path) -> tuple[Proposal, list[str]]:
    reasons: list[str] = []
    questions: list[str] = []

    if not _is_within(repo_root, target_root):
        reasons.append("assessment target is outside the repo, so this run is already using an external wiki root.")
        return Proposal("external shared wiki root", "high", reasons), questions

    relative_target = normalize_path(target_root.relative_to(repo_root).as_posix())
    existing_repo_local = (target_root / "index.md").exists() and (target_root / "current_focus.md").exists()
    if existing_repo_local:
        reasons.append(f"knowledge root already exists inside the repo at `{relative_target}`.")

    if (repo_root / ".obsidian").exists():
        reasons.append("repo root contains `.obsidian`, so the repository itself looks like a vault.")
        return Proposal(f"repo-local `{relative_target}`", "high", unique_messages(reasons)), unique_messages(questions)

    text_hits = _scan_text_signals(repo_root)
    if existing_repo_local:
        if text_hits:
            reasons.extend(text_hits[:3])
            questions.append(
                "Shared wiki signals were found. If the team wants a shared external root, confirm that path and rerun `rmem bootstrap-assess --target <shared-root>`."
            )
        return Proposal(f"repo-local `{relative_target}`", "high", unique_messages(reasons)), unique_messages(questions)

    if text_hits:
        reasons.extend(text_hits[:3])
        questions.append(
            "A shared-vault or external-wiki signal was found. If that is the real durable knowledge home, rerun `rmem bootstrap-assess --target <shared-root>` there."
        )
        return Proposal("external shared wiki root", "medium", unique_messages(reasons)), unique_messages(questions)

    reasons.append("no explicit shared-vault signal was detected, so repo-local `docs/knowledge` is the safest bootstrap default.")
    questions.append(
        "If the team already uses a shared external wiki root, override the target path before durable knowledge starts to accumulate."
    )
    return Proposal(f"repo-local `{relative_target}`", "medium", unique_messages(reasons)), unique_messages(questions)


def _declares_canon(text: str, canon_name: str) -> bool:
    lowered_name = canon_name.lower()
    markers = (
        f"실제 정본은 `{lowered_name}`",
        f"실제 상위 정책 정본은 `{lowered_name}`",
        f"상위 정책 정본: `{lowered_name}`",
        f"top-level canon is `{lowered_name}`",
        f"actual top-level canon is `{lowered_name}`",
    )
    return any(marker in text for marker in markers)


def _declares_self_as_canon(text: str, filename: str) -> bool:
    lowered_name = filename.lower()
    if _declares_canon(text, lowered_name):
        return True
    if f"이 문서는 이 저장소의 agent 작업 규칙 정본이다." in text:
        return True
    return False


def _infer_top_level_canon(repo_root: Path) -> tuple[Proposal, Proposal, list[str]]:
    claude = repo_root / "CLAUDE.md"
    agents = repo_root / "AGENTS.md"
    claude_text = _read_text(claude).lower()
    agents_text = _read_text(agents).lower()
    has_claude_skills = (repo_root / ".claude" / "skills").exists()
    has_agents_skills = (repo_root / ".agents" / "skills").exists()
    has_codex = (repo_root / ".codex").exists()

    reasons: list[str] = []
    questions: list[str] = []

    if agents.exists() and not claude.exists():
        reasons.append("`AGENTS.md` exists and `CLAUDE.md` does not.")
        return (
            Proposal("`AGENTS.md`", "high", reasons),
            Proposal("`codex-first`", "high", ["top-level canon is `AGENTS.md`."]),
            questions,
        )

    if claude.exists() and not agents.exists():
        reasons.append("`CLAUDE.md` exists and `AGENTS.md` does not.")
        return (
            Proposal("`CLAUDE.md`", "high", reasons),
            Proposal("`claude-first`", "high", ["top-level canon is `CLAUDE.md`."]),
            questions,
        )

    if agents.exists() and _declares_self_as_canon(agents_text, "AGENTS.md"):
        reasons.append("`AGENTS.md` explicitly declares itself as the canon.")
        return (
            Proposal("`AGENTS.md`", "high", reasons),
            Proposal("`codex-first`", "high", ["`AGENTS.md` is the declared top-level canon."]),
            questions,
        )

    if claude.exists() and _declares_self_as_canon(claude_text, "CLAUDE.md"):
        reasons.append("`CLAUDE.md` explicitly declares itself as the canon.")
        return (
            Proposal("`CLAUDE.md`", "high", reasons),
            Proposal("`claude-first`", "high", ["`CLAUDE.md` is the declared top-level canon."]),
            questions,
        )

    if agents.exists() and _declares_canon(agents_text, "CLAUDE.md"):
        reasons.append("`AGENTS.md` explicitly points to `CLAUDE.md` as the canon.")
        return (
            Proposal("`CLAUDE.md`", "high", reasons),
            Proposal("`claude-first`", "high", ["`AGENTS.md` is acting as a bridge to `CLAUDE.md`."]),
            questions,
        )

    if claude.exists() and _declares_canon(claude_text, "AGENTS.md"):
        reasons.append("`CLAUDE.md` explicitly points to `AGENTS.md` as the canon.")
        return (
            Proposal("`AGENTS.md`", "high", reasons),
            Proposal("`codex-first`", "high", ["`CLAUDE.md` is acting as a bridge to `AGENTS.md`."]),
            questions,
        )

    if has_claude_skills and not (has_agents_skills or has_codex):
        reasons.append("`.claude/skills/*` exists while `.agents/skills/*` and `.codex/*` do not.")
        return (
            Proposal("`CLAUDE.md`", "medium", reasons),
            Proposal("`claude-first`", "medium", ["`.claude/skills/*` looks like the active procedure layer."]),
            questions,
        )

    if (has_agents_skills or has_codex) and not has_claude_skills:
        reasons.append("`.agents/skills/*` or `.codex/*` exists while `.claude/skills/*` does not.")
        return (
            Proposal("`AGENTS.md`", "medium", reasons),
            Proposal("`codex-first`", "medium", ["Codex-native skill/rule files are present."]),
            questions,
        )

    if has_claude_skills and (has_agents_skills or has_codex):
        reasons.append("Both Claude-native and Codex-native procedure layers are present.")
        questions.append(
            "Both Claude-native and Codex-native agent layers are present. Which one is the actual top-level canon right now?"
        )
        return (
            Proposal("`CLAUDE.md`", "low", reasons),
            Proposal(
                "`claude-first`",
                "low",
                ["defaulting to the safer built-in starter because both ecosystems are present without an explicit canon signal."],
            ),
            unique_messages(questions),
        )

    reasons.append("no clear top-level canon signal was detected yet.")
    questions.append("Should the top-level canon be `CLAUDE.md` or `AGENTS.md` for this repository?")
    return (
        Proposal("`CLAUDE.md`", "low", reasons),
        Proposal("`claude-first`", "low", ["defaulting to the safer built-in starter because no clear canon signal was found."]),
        unique_messages(questions),
    )


def _build_assessment(repo_root: Path, target_root: Path) -> Assessment:
    config = _maybe_load_config(repo_root)
    knowledge_root, knowledge_questions = _infer_knowledge_root(repo_root, target_root)
    top_level_canon, agent_stack, canon_questions = _infer_top_level_canon(repo_root)
    primary_flow, flow_questions = _infer_primary_flow(repo_root, config)
    questions = unique_messages([*knowledge_questions, *canon_questions, *flow_questions])
    return Assessment(
        knowledge_root=knowledge_root,
        top_level_canon=top_level_canon,
        agent_stack=agent_stack,
        primary_flow=primary_flow,
        questions=questions,
    )


def _assessment_note_content(repo_root: Path, target_root: Path, assessment: Assessment) -> str:
    assessed_at = datetime.now().isoformat(timespec="seconds")
    target_label = (
        f"`{normalize_path(target_root.relative_to(repo_root).as_posix())}`"
        if _is_within(repo_root, target_root)
        else target_root.as_posix()
    )
    candidate_paths = assessment.primary_flow.selected_paths or ["none detected yet"]
    secondary_paths = assessment.primary_flow.secondary_paths or ["none detected yet"]
    questions = assessment.questions or ["No blocking user question is obvious right now."]
    return f"""# Bootstrap Assessment

## Summary

- assessed_at: `{assessed_at}`
- target_wiki_root: {target_label}
- proposed_knowledge_root: {assessment.knowledge_root.value} ({assessment.knowledge_root.confidence})
- proposed_top_level_canon: {assessment.top_level_canon.value} ({assessment.top_level_canon.confidence})
- proposed_agent_stack: {assessment.agent_stack.value} ({assessment.agent_stack.confidence})
- proposed_primary_flow: {assessment.primary_flow.summary} ({assessment.primary_flow.confidence})

## Knowledge Root Recommendation

{chr(10).join(f"- {reason}" for reason in assessment.knowledge_root.reasons)}

## Top-level Canon Recommendation

{chr(10).join(f"- {reason}" for reason in assessment.top_level_canon.reasons)}

## Agent Stack Recommendation

{chr(10).join(f"- {reason}" for reason in assessment.agent_stack.reasons)}

## Primary Flow Proposal

- summary: {assessment.primary_flow.summary}
{chr(10).join(f"- evidence: {reason}" for reason in assessment.primary_flow.reasons)}

## Candidate Runtime Paths

{chr(10).join(f"- primary candidate: `{path}`" for path in candidate_paths)}
{chr(10).join(f"- secondary/admin/debug candidate: `{path}`" for path in secondary_paths)}

## Questions For User If Needed

{chr(10).join(f"- {question}" for question in questions)}

## Recommended Next Steps

- run `rmem discover --mode full --write-inventory`
- run `rmem verify --mode full`
- run `rmem knowledge-verify --target <wiki-root>`
- run `rmem knowledge-lint --target <wiki-root>`
- confirm or override the proposed knowledge root, top-level canon, and primary flow before durable notes drift
"""


def _note_with_metadata(*, kind: str, status: str, sources: list[str], body: str, superseded_by: str = "") -> str:
    metadata: dict[str, object] = {
        "kind": kind,
        "status": status,
        "last_confirmed_at": date.today().isoformat(),
        "sources": sources,
    }
    if superseded_by:
        metadata["superseded_by"] = superseded_by
    return compose_note(body, metadata)


def _current_focus_seed(repo_root: Path, target_root: Path, assessment: Assessment) -> str:
    questions = assessment.questions[:3] or ["Confirm the proposed bootstrap assessment before treating it as canon."]
    return f"""# Current Focus

## Rule

- 이 페이지는 짧은 dashboard로 유지한다.
- reasoning이 길어지기 시작하면 `areas/*`, `decisions/*`, `experiments/*`로 승격한다.

## Priority Questions

 - proposed primary flow {assessment.primary_flow.summary} 를 현재 canon으로 받아들여도 되는가?
- proposed knowledge root {assessment.knowledge_root.value} 가 이 프로젝트의 durable knowledge home으로 맞는가?
- top-level canon {assessment.top_level_canon.value} 와 agent stack {assessment.agent_stack.value} 를 그대로 써도 되는가?

## Active Areas

- `areas/project_loop.md`
- `areas/production_surface.md`
- `areas/agent_operating_model.md`

## Active Decisions

- `decisions/repo_runtime_vs_shared_knowledge.md`
- `decisions/primary_flow_before_lab.md`
- `decisions/single_canon_with_thin_bridges.md`

## Open Questions

{chr(10).join(f"- {question}" for question in questions)}

## Next Useful Ingest

{chr(10).join(f"- inspect runtime path `{path}`" for path in assessment.primary_flow.selected_paths[:3]) or "- inspect the repo entry surfaces that should become the primary flow"}
- confirm whether any shared external wiki root should replace the current bootstrap target
- review `bootstrap_assessment.md`
"""


def _project_loop_seed(repo_root: Path, path: Path, assessment: Assessment) -> str:
    runtime_ref = _repo_doc_ref(repo_root, path, "docs/flows/runtime/current_runtime.md")
    overview_ref = _repo_doc_ref(repo_root, path, "docs/flows/flow_overview.md")
    sources = assessment.primary_flow.selected_paths or ["none detected yet"]
    body = f"""# Project Loop

## Purpose

- 이 페이지는 이 프로젝트가 사용자에게 어떤 loop를 제공하는지 적는 durable page다.

## Current Understanding

- bootstrap assessment는 현재 primary loop를 {assessment.primary_flow.summary} 로 제안한다.
- 현재 가장 강한 entry surface는 {", ".join(f"`{path}`" for path in sources)} 다.
- runtime docs가 설명하지 않는 product-level reasoning은 이 page에서 유지한다.

## Durable Rules

- 현재 runtime path truth는 runtime docs가 맡는다.
- 여기에는 "왜 이 loop가 좋은가"와 "무엇을 유지해야 하는가"를 적는다.
- detail session dump는 `current_focus.md`가 아니라 `experiments/*`나 `log.md`로 내린다.
- primary loop와 lab/admin/research lane을 섞지 않는다.

## Open Questions

{chr(10).join(f"- {question}" for question in assessment.questions[:2]) or "- 아직 닫히지 않은 product hypothesis나 operator burden을 적는다."}

## Deep Sources

- `../bootstrap_assessment.md`
- `../current_focus.md`
- `../product/README.md`
- {overview_ref}
- {runtime_ref}
"""
    return _note_with_metadata(
        kind="area",
        status="active",
        sources=["bootstrap_assessment.md", "repo docs/flows/flow_overview.md", "repo docs/flows/runtime/current_runtime.md"],
        body=body,
    )


def _production_surface_seed(repo_root: Path, path: Path, assessment: Assessment) -> str:
    runtime_ref = _repo_doc_ref(repo_root, path, "docs/flows/runtime/current_runtime.md")
    secondary = assessment.primary_flow.secondary_paths or ["none detected yet"]
    selected = assessment.primary_flow.selected_paths or ["none detected yet"]
    body = f"""# Production Surface

## Purpose

- primary user/operator가 실제로 먼저 읽고 먼저 쓰는 surface를 고정하는 durable page다.

## Current Understanding

- bootstrap assessment는 현재 primary surface를 {", ".join(f"`{item}`" for item in selected)} 로 제안한다.
- secondary/admin/debug 후보는 {", ".join(f"`{item}`" for item in secondary)} 다.
- primary flow를 먼저 고정해야 product narrative와 knowledge read-order가 흔들리지 않는다.

## Durable Rules

- primary flow를 먼저 정의하고, secondary/lab/debug surface는 뒤로 민다.
- 실험용 도구가 많아져도 `current_focus.md`와 hub read-order는 primary flow를 우선해야 한다.
- runtime docs는 실제 path truth를, 이 page는 "무엇을 먼저 보여줘야 하는가"를 맡는다.

## Open Questions

{chr(10).join(f"- {question}" for question in assessment.questions[:2]) or "- 어떤 tool/admin/debug lane이 primary flow를 흐리게 만들고 있는가?"}

## Related Decisions

- `../decisions/primary_flow_before_lab.md`

## Related Experiments

- `../experiments/knowledge_wiki_bootstrap.md`

## Deep Sources

- `../bootstrap_assessment.md`
- {runtime_ref}
"""
    return _note_with_metadata(
        kind="area",
        status="active",
        sources=["bootstrap_assessment.md", "repo docs/flows/runtime/current_runtime.md"],
        body=body,
    )


def _agent_operating_model_seed(assessment: Assessment) -> str:
    body = f"""# Agent Operating Model

## Purpose

- 사람과 LLM agent가 runtime docs와 knowledge wiki를 어떤 순서로 읽고 어디를 갱신해야 하는지 정리한다.

## Current Understanding

- bootstrap assessment는 top-level canon으로 {assessment.top_level_canon.value}, starter stack으로 {assessment.agent_stack.value} 를 제안한다.
- 상위 정책, 반복 절차, runtime truth, durable knowledge를 한 파일에 몰면 drift가 빠르게 생긴다.
- 얇은 bridge와 명확한 read-order가 있어야 mixed-agent 환경에서도 같은 판단을 공유할 수 있다.

## Durable Rules

- top-level canon은 하나만 고른다.
- top-level canon이 아닌 다른 entry file은 얇은 bridge로 유지한다.
- 반복 절차는 tool-native skill/runbook layer에 둔다.
- runtime truth는 repo `docs/flows/runtime/*`가 맡는다.
- durable product/algorithm/experiment reasoning은 knowledge wiki가 맡는다.
- Codex/Cursor hook은 runtime required doc 계산을 하드코딩하지 말고 `rmem gate`를 호출한다.

## Open Questions

{chr(10).join(f"- {question}" for question in assessment.questions if 'canon' in question.lower() or 'agent' in question.lower()) or "- 어떤 agent stack 파일을 정본으로 둘 것인가?"}

## Related Decisions

- `../decisions/repo_runtime_vs_shared_knowledge.md`
- `../decisions/primary_flow_before_lab.md`
- `../decisions/single_canon_with_thin_bridges.md`

## Related Experiments

- `../experiments/agent_stack_bootstrap.md`

## Deep Sources

- `../bootstrap_assessment.md`
- repo `docs/agent_overview.md`
"""
    return _note_with_metadata(
        kind="area",
        status="active",
        sources=["bootstrap_assessment.md", "repo docs/agent_overview.md", "CLAUDE.md", "AGENTS.md"],
        body=body,
    )


def _primary_flow_decision_seed(assessment: Assessment) -> str:
    secondary = assessment.primary_flow.secondary_paths or ["none detected yet"]
    body = f"""# Primary Flow Before Lab

## Context

- project가 커질수록 admin/debug/lab tooling이 늘어나고, primary user flow가 흐려지기 쉽다.
- bootstrap assessment는 현재 primary flow를 {assessment.primary_flow.summary} 로 제안한다.
- secondary/admin/debug 후보는 {", ".join(f"`{item}`" for item in secondary)} 다.

## Decision

- primary user/operator flow를 먼저 정의하고 hub read-order도 그 flow를 우선한다.
- 현재 working default는 {assessment.primary_flow.summary} 다.
- lab/debug/admin tool은 secondary lane으로 둔다.

## Why

- primary flow가 먼저 고정돼야 product loop와 knowledge read-order가 안정된다.
- 그렇지 않으면 giant scratchpad와 tool-first 탐색이 primary canon을 대체하게 된다.

## Revisit Signals

- 실제 사용자/운영자가 secondary surface를 primary보다 더 자주 쓰게 될 때
- project의 핵심 job-to-be-done이 바뀌어 primary surface 자체가 달라질 때
- bootstrap assessment의 low-confidence primary flow가 실제 runtime 사용 패턴과 다르게 드러날 때
"""
    return _note_with_metadata(
        kind="decision",
        status="active",
        sources=["bootstrap_assessment.md", "areas/production_surface.md"],
        body=body,
    )


def _single_canon_decision_seed(assessment: Assessment) -> str:
    body = f"""# Single Canon With Thin Bridges

## Context

- Claude, Codex, Cursor를 같이 쓰기 시작하면 `CLAUDE.md`, `AGENTS.md`, rule file, skill file이 각자 장문 정본으로 커지기 쉽다.
- bootstrap assessment는 현재 top-level canon으로 {assessment.top_level_canon.value}, starter stack으로 {assessment.agent_stack.value} 를 제안한다.

## Decision

- top-level policy canon은 하나만 고른다.
- 현재 working default는 {assessment.top_level_canon.value} 다.
- 나머지 top-level entry는 얇은 bridge나 reminder로 유지한다.
- runtime required doc 계산은 tool-specific rule 텍스트에 복제하지 말고 `rmem gate`에 위임한다.
- runtime truth와 durable knowledge는 agent top-level file이 아니라 공용 repo docs와 knowledge wiki에 남긴다.

## Why

- 단일 canon이 있어야 mixed-agent 환경에서도 상위 정책 drift를 줄일 수 있다.
- thin bridge 구조가 아니면 같은 규칙이 여러 파일에서 조금씩 다르게 자라기 쉽다.
- runtime/knowledge split까지 agent top-level file로 끌어올리면 다시 giant constitution 문제가 생긴다.

## Revisit Signals

- 실제 팀이 단일 tool만 쓰게 되어 bridge 자체가 필요 없어질 때
- 특정 tool의 native skill/runbook layer가 top-level canon보다 더 안정적인 정본이 될 때
- bootstrap assessment의 low-confidence canon proposal이 실제 team convention과 다르게 확인될 때
"""
    return _note_with_metadata(
        kind="decision",
        status="active",
        sources=["bootstrap_assessment.md", "areas/agent_operating_model.md", "repo docs/agent_overview.md"],
        body=body,
    )


def _append_log_entry(target_root: Path, entry: str) -> None:
    path = target_root / "log.md"
    existing = _read_text(path).rstrip()
    if existing:
        content = f"{existing}\n\n{entry.rstrip()}\n"
    else:
        content = entry.rstrip() + "\n"
    _write_text(path, content)


def _write_assessment_note(repo_root: Path, target_root: Path, assessment: Assessment) -> str:
    path = target_root / "bootstrap_assessment.md"
    existed = path.exists()
    _write_text(path, _assessment_note_content(repo_root, target_root, assessment))
    return "overwritten" if existed else "created"


def _maybe_seed_file(
    target_root: Path,
    relative_path: str,
    content: str,
    *,
    force_seed: bool,
    result: SeedResult,
) -> None:
    path = target_root / normalize_path(relative_path)
    existed = path.exists()
    current = _read_text(path)
    default = _asset_text(relative_path)
    _, current_body = split_frontmatter(current)
    _, default_body = split_frontmatter(default)

    if existed and not force_seed and current_body.rstrip() != default_body.rstrip():
        result.skipped.append(f"{normalize_path(relative_path)} (customized)")
        return

    _write_text(path, content)
    normalized = normalize_path(relative_path)
    if existed:
        result.overwritten.append(normalized)
    else:
        result.created.append(normalized)


def _seed_assessment_notes(repo_root: Path, target_root: Path, assessment: Assessment, *, force_seed: bool) -> SeedResult:
    result = SeedResult(created=[], overwritten=[], skipped=[])

    _maybe_seed_file(
        target_root,
        "current_focus.md",
        _current_focus_seed(repo_root, target_root, assessment),
        force_seed=force_seed,
        result=result,
    )
    _maybe_seed_file(
        target_root,
        "areas/project_loop.md",
        _project_loop_seed(repo_root, target_root / "areas" / "project_loop.md", assessment),
        force_seed=force_seed,
        result=result,
    )
    _maybe_seed_file(
        target_root,
        "areas/production_surface.md",
        _production_surface_seed(repo_root, target_root / "areas" / "production_surface.md", assessment),
        force_seed=force_seed,
        result=result,
    )
    _maybe_seed_file(
        target_root,
        "areas/agent_operating_model.md",
        _agent_operating_model_seed(assessment),
        force_seed=force_seed,
        result=result,
    )
    _maybe_seed_file(
        target_root,
        "decisions/primary_flow_before_lab.md",
        _primary_flow_decision_seed(assessment),
        force_seed=force_seed,
        result=result,
    )
    _maybe_seed_file(
        target_root,
        "decisions/single_canon_with_thin_bridges.md",
        _single_canon_decision_seed(assessment),
        force_seed=force_seed,
        result=result,
    )

    timestamp = datetime.now().date().isoformat()
    log_entry = f"""## [{timestamp}] bootstrap_assess | proposed knowledge root, canon, and primary flow

- proposed_knowledge_root: {assessment.knowledge_root.value} ({assessment.knowledge_root.confidence})
- proposed_top_level_canon: {assessment.top_level_canon.value} ({assessment.top_level_canon.confidence})
- proposed_agent_stack: {assessment.agent_stack.value} ({assessment.agent_stack.confidence})
- proposed_primary_flow: {assessment.primary_flow.summary} ({assessment.primary_flow.confidence})
- see: `bootstrap_assessment.md`
"""
    log_path = target_root / "log.md"
    log_existed = log_path.exists()
    _append_log_entry(target_root, log_entry)
    if log_existed:
        result.overwritten.append("log.md")
    else:
        result.created.append("log.md")
    return result


def _format_copy_result(result: InitResult) -> list[str]:
    return [
        f"- scaffold created: {len(result.created)}",
        f"- scaffold overwritten: {len(result.overwritten)}",
        f"- scaffold skipped: {len(result.skipped)}",
    ]


def run_bootstrap_assess(
    *,
    repo_root: str = ".",
    target: str = "docs/knowledge",
    seed: bool = True,
    force_seed: bool = False,
) -> tuple[int, str]:
    repo_path = Path(repo_root).expanduser().resolve()
    if not repo_path.exists() or not repo_path.is_dir():
        return 1, f"repo_root 가 유효한 디렉터리가 아닙니다: {repo_path.as_posix()}"

    target_path = Path(target).expanduser()
    if not target_path.is_absolute():
        target_path = (repo_path / target_path).resolve()
    else:
        target_path = target_path.resolve()

    scaffold_result = copy_knowledge_wiki_assets(target_path, force=False)
    assessment = _build_assessment(repo_path, target_path)
    assessment_note_status = _write_assessment_note(repo_path, target_path, assessment)
    seed_result = SeedResult(created=[], overwritten=[], skipped=[])
    if seed:
        seed_result = _seed_assessment_notes(repo_path, target_path, assessment, force_seed=force_seed)

    lines = [
        "bootstrap assessment",
        f"- repo_root: {repo_path.as_posix()}",
        f"- target: {target_path.as_posix()}",
        *_format_copy_result(scaffold_result),
        f"- assessment_note: bootstrap_assessment.md ({assessment_note_status})",
        f"- proposed_knowledge_root: {assessment.knowledge_root.value}",
        f"- knowledge_root_confidence: {assessment.knowledge_root.confidence}",
        f"- proposed_top_level_canon: {assessment.top_level_canon.value}",
        f"- top_level_canon_confidence: {assessment.top_level_canon.confidence}",
        f"- proposed_agent_stack: {assessment.agent_stack.value}",
        f"- agent_stack_confidence: {assessment.agent_stack.confidence}",
        f"- proposed_primary_flow: {assessment.primary_flow.summary}",
        f"- primary_flow_confidence: {assessment.primary_flow.confidence}",
    ]

    if assessment.questions:
        lines.append("- questions_for_user_if_needed:")
        lines.extend(f"  - {question}" for question in assessment.questions)

    if seed:
        lines.append(f"- seed_created: {len(seed_result.created)}")
        lines.extend(f"  - {path}" for path in seed_result.created)
        lines.append(f"- seed_overwritten: {len(seed_result.overwritten)}")
        lines.extend(f"  - {path}" for path in seed_result.overwritten)
        lines.append(f"- seed_skipped: {len(seed_result.skipped)}")
        lines.extend(f"  - {path}" for path in seed_result.skipped)
    else:
        lines.append("- seed: disabled")

    lines.append("- status: review")
    return 0, "\n".join(lines)
