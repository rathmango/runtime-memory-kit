from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from importlib.resources import files
from pathlib import Path
from typing import Iterable, Optional

from runtime_memory_kit.knowledge_notes import compose_note, read_text, split_frontmatter
from runtime_memory_kit.knowledge_targets import resolve_knowledge_target


@dataclass
class InitResult:
    created: list[str]
    overwritten: list[str]
    skipped: list[str]


ASSETS_ROOT = files("runtime_memory_kit") / "assets"

STARTER_METADATA_ORDER = ("kind", "status", "last_confirmed_at", "sources", "superseded_by")
STARTER_KNOWLEDGE_METADATA: dict[str, dict[str, object]] = {
    "areas/project_loop.md": {
        "kind": "area",
        "status": "active",
        "sources": ["repo docs/flows/flow_overview.md", "repo docs/flows/runtime/current_runtime.md"],
    },
    "areas/production_surface.md": {
        "kind": "area",
        "status": "active",
        "sources": ["repo docs/flows/runtime/current_runtime.md"],
    },
    "areas/system_contract.md": {
        "kind": "area",
        "status": "active",
        "sources": ["repo docs/flows/runtime/current_runtime.md"],
    },
    "areas/agent_operating_model.md": {
        "kind": "area",
        "status": "active",
        "sources": ["repo docs/agent_overview.md", "CLAUDE.md", "AGENTS.md"],
    },
    "areas/legacy_deep_notes.md": {
        "kind": "area",
        "status": "active",
        "sources": ["current_focus.md", "log.md"],
    },
    "decisions/repo_runtime_vs_shared_knowledge.md": {
        "kind": "decision",
        "status": "active",
        "sources": ["runtime_bridge.md", "repo docs/flows/runtime/current_runtime.md"],
    },
    "decisions/primary_flow_before_lab.md": {
        "kind": "decision",
        "status": "active",
        "sources": ["bootstrap_assessment.md", "areas/production_surface.md"],
    },
    "decisions/single_canon_with_thin_bridges.md": {
        "kind": "decision",
        "status": "active",
        "sources": ["areas/agent_operating_model.md", "repo docs/agent_overview.md"],
    },
    "experiments/knowledge_wiki_bootstrap.md": {
        "kind": "experiment",
        "status": "active",
        "sources": ["index.md", "current_focus.md"],
    },
    "experiments/agent_stack_bootstrap.md": {
        "kind": "experiment",
        "status": "active",
        "sources": ["areas/agent_operating_model.md", "repo docs/agent_overview.md"],
    },
}


def available_presets() -> list[str]:
    presets_root = ASSETS_ROOT / "presets"
    names: list[str] = []
    suffix = ".runtime-memory.config.json"
    for child in presets_root.iterdir():
        if not child.is_file():
            continue
        if not child.name.endswith(suffix):
            continue
        names.append(child.name[: -len(suffix)])
    return sorted(names)


def available_agent_stacks() -> list[str]:
    stacks_root = ASSETS_ROOT / "agent_stacks"
    if not stacks_root.is_dir():
        return []
    return sorted(child.name for child in stacks_root.iterdir() if child.is_dir())


def iter_asset_files(root, prefix: Path = Path()) -> Iterable[tuple[Path, object]]:
    for child in root.iterdir():
        next_prefix = prefix / child.name
        if child.is_dir():
            yield from iter_asset_files(child, next_prefix)
        else:
            yield next_prefix, child


def merge_init_results(base: InitResult, extra: InitResult) -> None:
    base.created.extend(extra.created)
    base.overwritten.extend(extra.overwritten)
    base.skipped.extend(extra.skipped)


def copy_asset_bundle(target_root: Path, bundle_name: str | Path, force: bool) -> InitResult:
    assets_root = ASSETS_ROOT / bundle_name
    result = InitResult(created=[], overwritten=[], skipped=[])
    for relative_path, asset_file in iter_asset_files(assets_root):
        target_path = target_root / relative_path
        target_path.parent.mkdir(parents=True, exist_ok=True)
        existed_before = target_path.exists()
        if existed_before and not force:
            result.skipped.append(target_path.as_posix())
            continue
        content = asset_file.read_text(encoding="utf-8")
        target_path.write_text(content, encoding="utf-8")
        if existed_before:
            result.overwritten.append(target_path.as_posix())
        else:
            result.created.append(target_path.as_posix())
    return result


def copy_default_assets(target_root: Path, force: bool) -> InitResult:
    return copy_asset_bundle(target_root=target_root, bundle_name="default", force=force)


def copy_knowledge_wiki_assets(target_root: Path, force: bool) -> InitResult:
    return copy_asset_bundle(target_root=target_root, bundle_name="knowledge_wiki", force=force)


def copy_raw_sources_assets(target_root: Path, force: bool) -> InitResult:
    return copy_asset_bundle(target_root=target_root, bundle_name="raw_sources", force=force)


def copy_agent_stack_assets(target_root: Path, stack: str, force: bool) -> InitResult:
    return copy_asset_bundle(target_root=target_root, bundle_name=Path("agent_stacks") / stack, force=force)


def _ordered_metadata(metadata: dict[str, object]) -> dict[str, object]:
    ordered: dict[str, object] = {}
    for key in STARTER_METADATA_ORDER:
        if key in metadata and metadata[key]:
            ordered[key] = metadata[key]
    for key, value in metadata.items():
        if key not in ordered and value:
            ordered[key] = value
    return ordered


def hydrate_knowledge_metadata(target_root: Path, touched_paths: list[str]) -> None:
    today = date.today().isoformat()
    for raw_path in touched_paths:
        path = Path(raw_path)
        try:
            relative_path = path.relative_to(target_root).as_posix()
        except ValueError:
            relative_path = raw_path

        metadata_seed = STARTER_KNOWLEDGE_METADATA.get(relative_path)
        if not metadata_seed:
            continue

        path = target_root / relative_path
        current = read_text(path)
        existing_metadata, body = split_frontmatter(current)
        if existing_metadata:
            continue

        metadata = dict(metadata_seed)
        metadata["last_confirmed_at"] = today
        path.write_text(compose_note(body, _ordered_metadata(metadata)), encoding="utf-8")


def write_preset_config(target_root: Path, preset: str, force: bool, result: InitResult) -> None:
    preset_name = f"{preset}.runtime-memory.config.json"
    asset_path = ASSETS_ROOT / "presets" / preset_name
    target_path = target_root / "runtime-memory.config.json"

    existed_before = target_path.exists()
    if existed_before and not force:
        result.skipped.append(target_path.as_posix())
        return

    target_path.write_text(asset_path.read_text(encoding="utf-8"), encoding="utf-8")
    if existed_before:
        result.overwritten.append(target_path.as_posix())
    else:
        result.created.append(target_path.as_posix())


def format_init_output(
    title: str,
    target_root: Path,
    result: InitResult,
    extra_lines: Optional[list[str]] = None,
) -> str:
    lines = [title, f"- target: {target_root.as_posix()}"]
    if extra_lines:
        lines.extend(extra_lines)
    lines.append(f"- created: {len(result.created)}")
    lines.extend(f"  - {path}" for path in result.created)
    lines.append(f"- overwritten: {len(result.overwritten)}")
    lines.extend(f"  - {path}" for path in result.overwritten)
    lines.append(f"- skipped: {len(result.skipped)}")
    lines.extend(f"  - {path}" for path in result.skipped)
    return "\n".join(lines)


def run_init(
    target: str,
    preset: str,
    force: bool = False,
    list_presets: bool = False,
    with_knowledge_wiki: bool = False,
    with_raw_sources: bool = False,
    with_agent_stack: bool = False,
    agent_stack: str = "claude-first",
) -> tuple[int, str]:
    presets = available_presets()
    agent_stacks = available_agent_stacks()
    if list_presets:
        lines = ["available runtime-memory presets"]
        lines.extend(f"- {name}" for name in presets)
        if agent_stacks:
            lines.append("")
            lines.append("available agent stacks")
            lines.extend(f"- {name}" for name in agent_stacks)
        return 0, "\n".join(lines)

    if preset not in presets:
        lines = [f"지원하지 않는 preset 입니다: {preset}", "available presets:"]
        lines.extend(f"- {name}" for name in presets)
        return 1, "\n".join(lines)

    if with_agent_stack and agent_stack not in agent_stacks:
        lines = [f"지원하지 않는 agent stack 입니다: {agent_stack}", "available agent stacks:"]
        lines.extend(f"- {name}" for name in agent_stacks)
        return 1, "\n".join(lines)

    target_root = Path(target).expanduser().resolve()
    target_root.mkdir(parents=True, exist_ok=True)
    result = copy_default_assets(target_root, force=force)
    write_preset_config(target_root, preset=preset, force=force, result=result)
    if with_knowledge_wiki:
        knowledge_root = target_root / "docs" / "knowledge"
        knowledge_result = copy_knowledge_wiki_assets(knowledge_root, force=force)
        hydrate_knowledge_metadata(knowledge_root, knowledge_result.created + knowledge_result.overwritten)
        merge_init_results(result, knowledge_result)
    if with_raw_sources:
        raw_root = target_root / "raw"
        merge_init_results(result, copy_raw_sources_assets(raw_root, force=force))
    if with_agent_stack:
        merge_init_results(result, copy_agent_stack_assets(target_root, stack=agent_stack, force=force))

    extra_lines = [f"- preset: {preset}"]
    if with_knowledge_wiki:
        extra_lines.append("- companion knowledge wiki: docs/knowledge")
        extra_lines.append(
            f"- next: rmem bootstrap-assess --repo-root {target_root.as_posix()} --target {knowledge_root.as_posix()}"
        )
    if with_raw_sources:
        extra_lines.append("- raw source library: raw")
        extra_lines.append("- source flow: drop fresh inputs into raw/inbox, promote curated immutable records into raw/sources")
    if with_agent_stack:
        extra_lines.append(f"- agent stack: {agent_stack}")
    return 0, format_init_output("runtime memory init", target_root, result, extra_lines=extra_lines)


def run_knowledge_init(
    target: str,
    force: bool = False,
    *,
    repo_root: Optional[str] = None,
    config_path: Optional[str] = None,
) -> tuple[int, str]:
    target_root = resolve_knowledge_target(target, repo_root=repo_root, config_path=config_path).target_root
    target_root.mkdir(parents=True, exist_ok=True)
    result = copy_knowledge_wiki_assets(target_root, force=force)
    hydrate_knowledge_metadata(target_root, result.created + result.overwritten)
    return 0, format_init_output(
        "knowledge wiki init",
        target_root,
        result,
        extra_lines=[
            "- next: run `rmem bootstrap-assess --repo-root <project-root> --target <this-root>` from the project repo",
        ],
    )


def run_source_init(target: str, force: bool = False) -> tuple[int, str]:
    target_root = Path(target).expanduser().resolve()
    target_root.mkdir(parents=True, exist_ok=True)
    result = copy_raw_sources_assets(target_root, force=force)
    return 0, format_init_output(
        "raw source init",
        target_root,
        result,
        extra_lines=[
            "- source flow: capture fresh immutable inputs in inbox/, promote curated records to sources/, keep attachments in assets/",
        ],
    )


def run_agent_init(
    target: str,
    stack: str = "claude-first",
    force: bool = False,
    list_stacks: bool = False,
) -> tuple[int, str]:
    stacks = available_agent_stacks()
    if list_stacks:
        lines = ["available agent stacks"]
        lines.extend(f"- {name}" for name in stacks)
        return 0, "\n".join(lines)

    if stack not in stacks:
        lines = [f"지원하지 않는 agent stack 입니다: {stack}", "available agent stacks:"]
        lines.extend(f"- {name}" for name in stacks)
        return 1, "\n".join(lines)

    target_root = Path(target).expanduser().resolve()
    target_root.mkdir(parents=True, exist_ok=True)
    result = copy_agent_stack_assets(target_root, stack=stack, force=force)
    return 0, format_init_output("agent stack init", target_root, result, extra_lines=[f"- stack: {stack}"])
