from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from runtime_memory_kit.common import load_json, normalize_path, unique_messages
from runtime_memory_kit.config import ProjectConfig
from runtime_memory_kit.discover import path_matches_rule, run_discovery
from runtime_memory_kit.verify import run_verifier


@dataclass(frozen=True)
class GateEvaluation:
    changed_paths: list[str]
    candidate_paths: list[str]
    active_rules: list[dict[str, Any]]
    required_docs: list[str]
    missing_docs: list[str]
    missing_episode: bool
    episode_dir: str
    discovery_output: Optional[str]
    verifier_output: Optional[str]

    @property
    def active_rule_ids(self) -> list[str]:
        out: list[str] = []
        for raw_rule in self.active_rules:
            raw_rule_id = raw_rule.get("id")
            if isinstance(raw_rule_id, str) and raw_rule_id.strip():
                out.append(raw_rule_id.strip())
        return out

    @property
    def ok(self) -> bool:
        return not (self.discovery_output or self.missing_docs or self.missing_episode or self.verifier_output)


def collect_config_only_paths(config: ProjectConfig) -> set[str]:
    config_only_paths = {
        normalize_path(config.config_path.relative_to(config.repo_root).as_posix()),
    }
    for raw_path in config.paths.values():
        config_only_paths.add(normalize_path(raw_path))
    return config_only_paths


def resolve_flow_docs_root(config: ProjectConfig) -> str:
    return normalize_path(str(Path(config.required_path("flow_overview")).parent))


def resolve_episode_dir(config: ProjectConfig, update_map: dict[str, Any]) -> str:
    raw_episode_dir = update_map.get("episode_dir")
    if isinstance(raw_episode_dir, str) and raw_episode_dir.strip():
        return normalize_path(raw_episode_dir)

    runtime_root = config.paths.get("runtime_root")
    if isinstance(runtime_root, str) and runtime_root.strip():
        return normalize_path(f"{runtime_root.rstrip('/')}/episodes")

    return "docs/flows/runtime/episodes"


def is_flow_doc_path(path: str, flow_docs_root: str) -> bool:
    return path == flow_docs_root or path.startswith(f"{flow_docs_root}/")


def matches_filesystem_scan_root(path: str, raw_entry: dict[str, Any]) -> bool:
    root_value = raw_entry.get("path")
    if not isinstance(root_value, str) or not root_value.strip():
        return False

    root = normalize_path(root_value)
    if path != root and not path.startswith(f"{root}/"):
        return False

    relative = path[len(root) :].lstrip("/")
    if not relative:
        return False

    glob_pattern = str(raw_entry.get("glob", "**/*"))
    if glob_pattern and not Path(relative).match(glob_pattern):
        return False

    extensions = raw_entry.get("extensions")
    if isinstance(extensions, list) and extensions:
        allowed_suffixes = {
            str(raw_extension)
            for raw_extension in extensions
            if isinstance(raw_extension, str) and raw_extension
        }
        if Path(relative).suffix not in allowed_suffixes:
            return False

    return True


def collect_candidate_runtime_paths(
    config: ProjectConfig,
    changed_paths: list[str],
    features: list[dict[str, Any]],
    update_map: dict[str, Any],
) -> list[str]:
    flow_docs_root = resolve_flow_docs_root(config)
    config_only_paths = collect_config_only_paths(config)
    discover_settings = config.discover
    scan_roots = discover_settings.get("scan_roots", {})
    if not isinstance(scan_roots, dict):
        scan_roots = {}

    feature_rules = [
        raw_feature.get("discovery")
        for raw_feature in features
        if isinstance(raw_feature, dict) and isinstance(raw_feature.get("discovery"), dict)
    ]
    update_rules = [
        raw_rule
        for raw_rule in update_map.get("rules", [])
        if isinstance(raw_rule, dict)
    ]

    candidates: list[str] = []
    seen: set[str] = set()
    for raw_path in changed_paths:
        path = normalize_path(raw_path)
        if not path or path in seen:
            continue
        seen.add(path)

        if path in config_only_paths or is_flow_doc_path(path, flow_docs_root):
            continue

        if any(path_matches_rule(path, raw_rule) for raw_rule in feature_rules):
            candidates.append(path)
            continue

        if any(path_matches_rule(path, raw_rule) for raw_rule in update_rules):
            candidates.append(path)
            continue

        for raw_entry in scan_roots.values():
            if not isinstance(raw_entry, dict):
                continue
            if str(raw_entry.get("kind", "filesystem")) != "filesystem":
                continue
            if matches_filesystem_scan_root(path, raw_entry):
                candidates.append(path)
                break

    return candidates


def collect_active_update_rules(
    candidate_paths: list[str],
    features: list[dict[str, Any]],
    update_map: dict[str, Any],
) -> list[dict[str, Any]]:
    ordered_rules: list[dict[str, Any]] = []
    rule_map: dict[str, dict[str, Any]] = {}
    for raw_rule in update_map.get("rules", []):
        if not isinstance(raw_rule, dict):
            continue
        raw_rule_id = raw_rule.get("id")
        if not isinstance(raw_rule_id, str) or not raw_rule_id.strip():
            continue
        rule_id = raw_rule_id.strip()
        ordered_rules.append(raw_rule)
        rule_map[rule_id] = raw_rule

    active_rule_ids: set[str] = set()
    for path in candidate_paths:
        for raw_feature in features:
            if not isinstance(raw_feature, dict):
                continue
            discovery_rules = raw_feature.get("discovery")
            if not isinstance(discovery_rules, dict):
                continue
            if not path_matches_rule(path, discovery_rules):
                continue
            raw_rule_id = raw_feature.get("update_map_rule_id", raw_feature.get("id"))
            if isinstance(raw_rule_id, str) and raw_rule_id.strip():
                active_rule_ids.add(raw_rule_id.strip())

    for raw_rule in ordered_rules:
        raw_rule_id = raw_rule.get("id")
        if not isinstance(raw_rule_id, str) or not raw_rule_id.strip():
            continue
        if any(path_matches_rule(path, raw_rule) for path in candidate_paths):
            active_rule_ids.add(raw_rule_id.strip())

    return [
        raw_rule
        for raw_rule in ordered_rules
        if isinstance(raw_rule.get("id"), str) and raw_rule.get("id", "").strip() in active_rule_ids
    ]


def collect_required_docs(update_map: dict[str, Any], active_rules: list[dict[str, Any]]) -> list[str]:
    required_docs: set[str] = set()

    for raw_path in update_map.get("always_required_docs", []):
        if isinstance(raw_path, str) and raw_path.strip():
            required_docs.add(normalize_path(raw_path))

    for raw_rule in active_rules:
        for raw_path in raw_rule.get("required_docs", []):
            if isinstance(raw_path, str) and raw_path.strip():
                required_docs.add(normalize_path(raw_path))

    return sorted(required_docs)


def collect_changed_flow_docs(changed_paths: list[str], flow_docs_root: str) -> set[str]:
    return {
        normalize_path(raw_path)
        for raw_path in changed_paths
        if is_flow_doc_path(normalize_path(raw_path), flow_docs_root)
    }


def collect_episode_docs(changed_docs: set[str], episode_dir: str) -> set[str]:
    return {
        path
        for path in changed_docs
        if path.startswith(f"{episode_dir}/") and not path.endswith("_TEMPLATE.md")
    }


def build_text_output(
    changed_paths: list[str],
    candidate_paths: list[str],
    active_rules: list[dict[str, Any]],
    required_docs: list[str],
    missing_docs: list[str],
    missing_episode: bool,
    episode_dir: str,
    discovery_output: Optional[str] = None,
    verifier_output: Optional[str] = None,
) -> str:
    lines = [
        "runtime gate",
        f"- changed: {len(changed_paths)} paths",
        f"- runtime candidates: {len(candidate_paths)}",
    ]

    if candidate_paths:
        lines.extend(f"  - {path}" for path in candidate_paths[:10])
        if len(candidate_paths) > 10:
            lines.append(f"  - ... {len(candidate_paths) - 10} more")

    if active_rules:
        lines.append("- matched update rules:")
        lines.extend(
            f"  - {str(raw_rule.get('id', 'runtime_rule'))}"
            for raw_rule in active_rules
        )
    else:
        lines.append("- matched update rules: none")

    if required_docs:
        lines.append("- required docs:")
        lines.extend(f"  - {path}" for path in required_docs)

    if discovery_output:
        lines.append("- discovery:")
        lines.extend(f"  {line}" for line in discovery_output.splitlines())

    if missing_docs:
        lines.append("- missing docs in change set:")
        lines.extend(f"  - {path}" for path in missing_docs)

    if missing_episode:
        lines.append(f"- missing episode doc in change set: {episode_dir}/<YYYY-MM-DD_*.md>")

    if verifier_output:
        lines.append("- verifier:")
        lines.extend(f"  {line}" for line in verifier_output.splitlines())

    if discovery_output or missing_docs or missing_episode or verifier_output:
        lines.append("- status: blocked")
    else:
        lines.append("- status: clean")

    return "\n".join(lines)


def build_hook_output(
    candidate_paths: list[str],
    active_rules: list[dict[str, Any]],
    missing_docs: list[str],
    missing_episode: bool,
    episode_dir: str,
    discovery_output: Optional[str] = None,
    verifier_output: Optional[str] = None,
) -> str:
    if discovery_output:
        preview = " ".join(discovery_output.splitlines()[:2])
        return f"runtime gate 실패: {preview}"

    if missing_docs:
        preview = ", ".join(missing_docs[:5])
        return (
            f"runtime gate 실패: 같은 변경셋에 필요한 runtime 문서가 없습니다 ({preview}). "
            "update_map 기준 문서를 같이 반영하세요."
        )

    if missing_episode:
        return (
            f"runtime gate 실패: episode 문서가 필요합니다 ({episode_dir}/<YYYY-MM-DD_*.md>). "
            "코드와 runtime 문서 변경을 묶어 기록하세요."
        )

    if verifier_output:
        preview = " ".join(verifier_output.splitlines()[:2])
        return f"runtime gate 실패: {preview}"

    if not candidate_paths:
        return "runtime gate clean: no runtime candidate paths"

    if not active_rules:
        return "runtime gate clean: no matching update_map rules"

    return "runtime gate clean"


def evaluate_gate(
    config: ProjectConfig,
    paths: list[str],
) -> GateEvaluation:
    if not paths:
        raise ValueError("gate 모드에는 --paths 가 필요합니다.")

    changed_paths = sorted(
        {
            normalize_path(raw_path)
            for raw_path in paths
            if isinstance(raw_path, str) and raw_path.strip()
        }
    )
    if not changed_paths:
        raise ValueError("gate 모드에는 비어 있지 않은 path 목록이 필요합니다.")

    feature_registry = load_json(config.resolve(config.required_path("feature_registry")))
    update_map = load_json(config.resolve(config.required_path("update_map")))
    raw_features = feature_registry.get("features", [])
    features = [raw_feature for raw_feature in raw_features if isinstance(raw_feature, dict)] if isinstance(raw_features, list) else []

    candidate_paths = collect_candidate_runtime_paths(config, changed_paths, features, update_map)
    active_rules = collect_active_update_rules(candidate_paths, features, update_map)
    required_docs = collect_required_docs(update_map, active_rules)

    flow_docs_root = resolve_flow_docs_root(config)
    changed_flow_docs = collect_changed_flow_docs(changed_paths, flow_docs_root)
    missing_docs = [path for path in required_docs if path not in changed_flow_docs]

    episode_dir = resolve_episode_dir(config, update_map)
    require_episode = any(bool(raw_rule.get("require_episode")) for raw_rule in active_rules)
    missing_episode = require_episode and not collect_episode_docs(changed_flow_docs, episode_dir)

    discovery_output: Optional[str] = None
    if candidate_paths:
        discovery_status, discovery_text = run_discovery(config=config, mode="targeted", paths=candidate_paths)
        if discovery_status != 0:
            discovery_output = discovery_text

    verifier_output: Optional[str] = None
    if not discovery_output and not missing_docs and not missing_episode and required_docs:
        verifier_status, verifier_text = run_verifier(config=config, mode="minimal", paths=required_docs)
        if verifier_status != 0:
            verifier_output = verifier_text

    missing_docs = unique_messages(missing_docs)

    return GateEvaluation(
        changed_paths=changed_paths,
        candidate_paths=candidate_paths,
        active_rules=active_rules,
        required_docs=required_docs,
        missing_docs=missing_docs,
        missing_episode=missing_episode,
        episode_dir=episode_dir,
        discovery_output=discovery_output,
        verifier_output=verifier_output,
    )


def run_gate(
    config: ProjectConfig,
    paths: list[str],
    output_format: str = "text",
) -> tuple[int, str]:
    try:
        evaluation = evaluate_gate(config=config, paths=paths)
    except ValueError as exc:
        return 1, str(exc)

    if output_format == "hook":
        output = build_hook_output(
            candidate_paths=evaluation.candidate_paths,
            active_rules=evaluation.active_rules,
            missing_docs=evaluation.missing_docs,
            missing_episode=evaluation.missing_episode,
            episode_dir=evaluation.episode_dir,
            discovery_output=evaluation.discovery_output,
            verifier_output=evaluation.verifier_output,
        )
    else:
        output = build_text_output(
            changed_paths=evaluation.changed_paths,
            candidate_paths=evaluation.candidate_paths,
            active_rules=evaluation.active_rules,
            required_docs=evaluation.required_docs,
            missing_docs=evaluation.missing_docs,
            missing_episode=evaluation.missing_episode,
            episode_dir=evaluation.episode_dir,
            discovery_output=evaluation.discovery_output,
            verifier_output=evaluation.verifier_output,
        )

    status = 0 if evaluation.ok else 1
    return status, output
