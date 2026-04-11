from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

from runtime_memory_kit.config import ProjectConfig, find_config, load_project_config


AUTO_TARGET_SENTINELS = {"@auto", "auto"}
PROJECT_WIKI_ROOT_ENVS = ("RUNTIME_MEMORY_PROJECT_WIKI_ROOT", "OBSIDIAN_PROJECT_WIKI_ROOT")
PROJECT_WIKIS_ROOT_ENVS = ("RUNTIME_MEMORY_PROJECT_WIKIS_ROOT", "OBSIDIAN_PROJECT_WIKIS_ROOT")
PROJECT_WIKI_SLUG_ENVS = ("RUNTIME_MEMORY_PROJECT_WIKI_SLUG", "OBSIDIAN_PROJECT_WIKI_SLUG")
DEFAULT_REPO_LOCAL_KNOWLEDGE_ROOT = "docs/knowledge"


@dataclass
class KnowledgeTargetResolution:
    target_root: Path
    mode: str
    source: str
    repo_root: Path
    project_slug: str


def slug_token(value: object, *, fallback: str = "project", max_len: int = 64) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", str(value or "").strip().lower()).strip("-")
    if not cleaned:
        cleaned = fallback
    return cleaned[:max_len] or fallback


def load_optional_project_config(
    *,
    repo_root: Optional[str] = None,
    config_path: Optional[str] = None,
) -> Optional[ProjectConfig]:
    try:
        if repo_root or config_path:
            return load_project_config(repo_root=repo_root, config_path=config_path)
        found = find_config(Path.cwd())
        return load_project_config(config_path=found.as_posix())
    except ValueError:
        return None


def _env_first(names: Sequence[str]) -> str:
    for name in names:
        value = str(os.getenv(name, "")).strip()
        if value:
            return value
    return ""


def _resolve_repo_root(config: Optional[ProjectConfig], repo_root: Optional[str]) -> Path:
    if config is not None:
        return config.repo_root.resolve()
    if str(repo_root or "").strip():
        return Path(str(repo_root).strip()).expanduser().resolve()
    try:
        found = find_config(Path.cwd())
        return found.parent.resolve()
    except ValueError:
        return Path.cwd().resolve()


def repo_name_from_remote_url(url: str) -> str:
    cleaned = str(url or "").strip().rstrip("/")
    if not cleaned:
        return ""
    cleaned = re.sub(r"\.git$", "", cleaned)
    tail = cleaned.rsplit("/", 1)[-1]
    tail = tail.rsplit(":", 1)[-1]
    return tail.strip()


def run_git(args: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd.as_posix(),
        capture_output=True,
        text=True,
        check=False,
    )


def resolve_upstream_ref(cwd: Path) -> str | None:
    branch_result = run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd)
    if branch_result.returncode != 0:
        return None
    branch_name = branch_result.stdout.strip()
    if not branch_name or branch_name == "HEAD":
        return None
    upstream_result = run_git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}"], cwd)
    if upstream_result.returncode != 0:
        return None
    upstream_ref = upstream_result.stdout.strip()
    return upstream_ref or None


def current_branch_name(cwd: Path) -> str:
    result = run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd)
    if result.returncode != 0:
        return ""
    branch_name = result.stdout.strip()
    if branch_name == "HEAD":
        return ""
    return branch_name


def preferred_git_remotes(cwd: Path) -> list[str]:
    names: list[str] = []

    upstream_ref = resolve_upstream_ref(cwd)
    if upstream_ref:
        remote_name = upstream_ref.split("/", 1)[0].strip()
        if remote_name:
            names.append(remote_name)

    branch_name = current_branch_name(cwd)
    if branch_name:
        branch_remote = run_git(["config", "--get", f"branch.{branch_name}.remote"], cwd)
        if branch_remote.returncode == 0:
            remote_name = branch_remote.stdout.strip()
            if remote_name:
                names.append(remote_name)

    names.extend(["origin", "upstream"])

    remotes = run_git(["remote"], cwd)
    if remotes.returncode == 0:
        names.extend(line.strip() for line in remotes.stdout.splitlines() if line.strip())

    deduped: list[str] = []
    seen: set[str] = set()
    for name in names:
        if name and name not in seen:
            seen.add(name)
            deduped.append(name)
    return deduped


def configured_project_wiki_slug(config: Optional[ProjectConfig]) -> str:
    slug_override = _env_first(PROJECT_WIKI_SLUG_ENVS)
    if slug_override:
        return slug_token(slug_override, fallback="project", max_len=64)
    if config is None:
        return ""
    try:
        project_wiki = config.project_wiki
    except ValueError:
        return ""
    configured_slug = str(project_wiki.get("slug", "")).strip()
    if configured_slug:
        return slug_token(configured_slug, fallback="project", max_len=64)
    return ""


def remote_repo_slug(repo_root: Path) -> str:
    for remote_name in preferred_git_remotes(repo_root):
        remote_url = run_git(["config", "--get", f"remote.{remote_name}.url"], repo_root)
        if remote_url.returncode != 0:
            continue
        repo_name = repo_name_from_remote_url(remote_url.stdout)
        if repo_name:
            return slug_token(repo_name, fallback="project", max_len=64)
    return ""


def repo_slug_from_root(repo_root: Path, *, config: Optional[ProjectConfig]) -> str:
    configured_slug = configured_project_wiki_slug(config)
    if configured_slug:
        return configured_slug
    remote_slug = remote_repo_slug(repo_root)
    if remote_slug:
        return remote_slug
    return slug_token(repo_root.name, fallback="project", max_len=64)


def resolve_external_project_wiki_root(
    *,
    repo_root: Optional[str] = None,
    config_path: Optional[str] = None,
) -> Optional[KnowledgeTargetResolution]:
    config = load_optional_project_config(repo_root=repo_root, config_path=config_path)
    resolved_repo_root = _resolve_repo_root(config, repo_root)

    explicit_root = _env_first(PROJECT_WIKI_ROOT_ENVS)
    if explicit_root:
        target_root = Path(explicit_root).expanduser().resolve()
        return KnowledgeTargetResolution(
            target_root=target_root,
            mode="external_shared",
            source="project_wiki_root_env",
            repo_root=resolved_repo_root,
            project_slug=repo_slug_from_root(resolved_repo_root, config=config),
        )

    projects_root = _env_first(PROJECT_WIKIS_ROOT_ENVS)
    if not projects_root:
        return None

    project_slug = repo_slug_from_root(resolved_repo_root, config=config)
    target_root = Path(projects_root).expanduser().resolve() / project_slug
    return KnowledgeTargetResolution(
        target_root=target_root,
        mode="external_shared",
        source="project_wikis_root_env",
        repo_root=resolved_repo_root,
        project_slug=project_slug,
    )


def resolve_repo_local_knowledge_root(
    *,
    repo_root: Optional[str] = None,
    config_path: Optional[str] = None,
) -> KnowledgeTargetResolution:
    config = load_optional_project_config(repo_root=repo_root, config_path=config_path)
    resolved_repo_root = _resolve_repo_root(config, repo_root)
    project_slug = repo_slug_from_root(resolved_repo_root, config=config)
    target_root = (resolved_repo_root / DEFAULT_REPO_LOCAL_KNOWLEDGE_ROOT).resolve()
    return KnowledgeTargetResolution(
        target_root=target_root,
        mode="repo_local",
        source="repo_default",
        repo_root=resolved_repo_root,
        project_slug=project_slug,
    )


def resolve_knowledge_target(
    target: Optional[str],
    *,
    repo_root: Optional[str] = None,
    config_path: Optional[str] = None,
) -> KnowledgeTargetResolution:
    raw_target = str(target or "").strip()
    config = load_optional_project_config(repo_root=repo_root, config_path=config_path)
    resolved_repo_root = _resolve_repo_root(config, repo_root)
    project_slug = repo_slug_from_root(resolved_repo_root, config=config)

    if raw_target and raw_target not in AUTO_TARGET_SENTINELS:
        candidate = Path(raw_target).expanduser()
        target_root = candidate.resolve() if candidate.is_absolute() else (resolved_repo_root / candidate).resolve()
        return KnowledgeTargetResolution(
            target_root=target_root,
            mode="explicit",
            source="explicit_target",
            repo_root=resolved_repo_root,
            project_slug=project_slug,
        )

    external = resolve_external_project_wiki_root(repo_root=repo_root, config_path=config_path)
    if external is not None:
        return external

    return resolve_repo_local_knowledge_root(repo_root=repo_root, config_path=config_path)


def run_knowledge_path(
    *,
    repo_root: Optional[str] = None,
    config_path: Optional[str] = None,
    mode: str = "auto",
    output_format: str = "text",
) -> tuple[int, str]:
    if mode not in {"auto", "external", "repo-local"}:
        return 1, f"지원하지 않는 mode 입니다: {mode}"
    if output_format not in {"text", "path"}:
        return 1, f"지원하지 않는 output_format 입니다: {output_format}"

    resolution: Optional[KnowledgeTargetResolution]
    if mode == "external":
        resolution = resolve_external_project_wiki_root(repo_root=repo_root, config_path=config_path)
        if resolution is None:
            return (
                1,
                "external shared wiki root 를 해석하지 못했습니다. "
                "RUNTIME_MEMORY_PROJECT_WIKI_ROOT 또는 RUNTIME_MEMORY_PROJECT_WIKIS_ROOT 를 설정하세요.",
            )
    elif mode == "repo-local":
        resolution = resolve_repo_local_knowledge_root(repo_root=repo_root, config_path=config_path)
    else:
        resolution = resolve_knowledge_target("@auto", repo_root=repo_root, config_path=config_path)

    if output_format == "path":
        return 0, resolution.target_root.as_posix()

    lines = [
        "knowledge path",
        f"- target: {resolution.target_root.as_posix()}",
        f"- mode: {resolution.mode}",
        f"- source: {resolution.source}",
        f"- repo_root: {resolution.repo_root.as_posix()}",
        f"- project_slug: {resolution.project_slug}",
    ]
    return 0, "\n".join(lines)
