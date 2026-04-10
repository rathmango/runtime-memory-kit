from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from runtime_memory_kit.common import load_json, normalize_path, unique_messages, write_json
from runtime_memory_kit.config import ProjectConfig


def path_matches_rule(path: str, rule: dict[str, Any]) -> bool:
    normalized = normalize_path(path)
    lowered = normalized.lower()

    for raw_path in rule.get("exact_paths", []):
        if isinstance(raw_path, str) and normalize_path(raw_path) == normalized:
            return True

    for raw_prefix in rule.get("path_prefixes", []):
        if isinstance(raw_prefix, str) and normalized.startswith(normalize_path(raw_prefix)):
            return True

    for raw_keyword in rule.get("path_keywords", []):
        if isinstance(raw_keyword, str) and raw_keyword.lower() in lowered:
            return True

    for raw_glob in rule.get("glob_patterns", []):
        if isinstance(raw_glob, str) and Path(normalized).match(raw_glob):
            return True

    return False


def is_ignored(path: str, ignore_rules: dict[str, Any]) -> bool:
    normalized = normalize_path(path)
    lowered = normalized.lower()

    for raw_path in ignore_rules.get("exact_paths", []):
        if isinstance(raw_path, str) and normalize_path(raw_path) == normalized:
            return True

    for raw_prefix in ignore_rules.get("path_prefixes", []):
        if isinstance(raw_prefix, str) and normalized.startswith(normalize_path(raw_prefix)):
            return True

    for raw_suffix in ignore_rules.get("path_suffixes", []):
        if isinstance(raw_suffix, str) and normalized.endswith(raw_suffix):
            return True

    for raw_contains in ignore_rules.get("path_contains", []):
        if isinstance(raw_contains, str) and raw_contains.lower() in lowered:
            return True

    for raw_glob in ignore_rules.get("glob_patterns", []):
        if isinstance(raw_glob, str) and Path(normalized).match(raw_glob):
            return True

    return False


def should_include_inventory_item(raw_item: Any) -> bool:
    if not isinstance(raw_item, dict):
        return False
    if raw_item.get("enabled", True) is False:
        return False
    if raw_item.get("include_in_runtime_memory", True) is False:
        return False
    return True


def iter_filesystem_surfaces(repo_root: Path, entry: dict[str, Any]) -> list[dict[str, str]]:
    root_value = entry.get("path")
    if not isinstance(root_value, str) or not root_value.strip():
        return []

    surface_type = str(entry.get("surface_type", "file_surface"))
    glob_pattern = str(entry.get("glob", "**/*"))
    extensions = entry.get("extensions")

    root_path = repo_root / normalize_path(root_value)
    if not root_path.exists():
        return []

    surfaces: list[dict[str, str]] = []
    for path in sorted(root_path.glob(glob_pattern)):
        if not path.is_file():
            continue
        if isinstance(extensions, list) and extensions:
            if path.suffix not in {str(ext) for ext in extensions if isinstance(ext, str)}:
                continue
        surfaces.append(
            {
                "path": normalize_path(path.relative_to(repo_root).as_posix()),
                "surface_type": surface_type,
            }
        )
    return surfaces


def iter_inventory_surfaces(repo_root: Path, entry: dict[str, Any]) -> tuple[list[dict[str, str]], dict[str, Any], list[str]]:
    inventory_value = entry.get("path")
    if not isinstance(inventory_value, str) or not inventory_value.strip():
        return [], {}, []

    inventory_path = repo_root / normalize_path(inventory_value)
    try:
        inventory = load_json(inventory_path)
    except ValueError as exc:
        return [], {}, [str(exc)]

    raw_surfaces = inventory.get("surfaces", [])
    if not isinstance(raw_surfaces, list):
        return [], {}, [f"inventory surfaces 는 배열이어야 합니다: {inventory_path.as_posix()}"]

    source_meta = inventory.get("source", {})
    if not isinstance(source_meta, dict):
        source_meta = {}

    surfaces: list[dict[str, str]] = []
    for raw_item in raw_surfaces:
        if not should_include_inventory_item(raw_item):
            continue
        raw_path = raw_item.get("path")
        if not isinstance(raw_path, str) or not raw_path.strip():
            continue
        surfaces.append(
            {
                "path": normalize_path(raw_path),
                "surface_type": str(raw_item.get("surface_type", entry.get("surface_type", "inventory_surface"))),
            }
        )
    return surfaces, source_meta, []


def collect_update_rule_ids(update_map: dict[str, Any]) -> set[str]:
    rule_ids: set[str] = set()
    for raw_rule in update_map.get("rules", []):
        if not isinstance(raw_rule, dict):
            continue
        raw_id = raw_rule.get("id")
        if isinstance(raw_id, str) and raw_id.strip():
            rule_ids.add(raw_id)
    return rule_ids


def validate_feature_registry(features: list[dict[str, Any]], update_rule_ids: set[str]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()

    for feature in features:
        if not isinstance(feature, dict):
            errors.append("feature_registry.json 의 features 항목은 object여야 합니다.")
            continue

        feature_id = feature.get("id")
        if not isinstance(feature_id, str) or not feature_id.strip():
            errors.append("feature_registry.json 의 각 feature에는 id 문자열이 필요합니다.")
            continue

        if feature_id in seen_ids:
            errors.append(f"feature_registry.json 에 중복 feature id 가 있습니다: {feature_id}")
        seen_ids.add(feature_id)

        update_rule_id = feature.get("update_map_rule_id", feature_id)
        if not isinstance(update_rule_id, str) or not update_rule_id.strip():
            errors.append(f"{feature_id}: update_map_rule_id 는 비어 있을 수 없습니다.")
        elif update_rule_id not in update_rule_ids:
            errors.append(f"{feature_id}: update_map.json 에 rule `{update_rule_id}` 가 없습니다.")

        discovery_rules = feature.get("discovery")
        if not isinstance(discovery_rules, dict):
            errors.append(f"{feature_id}: discovery object가 필요합니다.")
            continue

        has_any_rule = any(
            isinstance(discovery_rules.get(key), list) and discovery_rules.get(key)
            for key in ("exact_paths", "path_prefixes", "path_keywords", "glob_patterns")
        )
        if not has_any_rule:
            errors.append(f"{feature_id}: discovery rule이 비어 있습니다.")

    return errors


def collect_matched_features(path: str, features: list[dict[str, Any]]) -> list[str]:
    matched: list[str] = []
    for feature in features:
        if not isinstance(feature, dict):
            continue
        rules = feature.get("discovery", {})
        if not isinstance(rules, dict):
            continue
        if path_matches_rule(path, rules):
            feature_id = feature.get("id")
            if isinstance(feature_id, str) and feature_id.strip():
                matched.append(feature_id)
    return matched


def discover_repo_surfaces(config: ProjectConfig) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    discover_settings = config.discover
    scan_roots = discover_settings.get("scan_roots", {})
    ignore_rules = discover_settings.get("ignore", {})

    if not isinstance(scan_roots, dict):
        raise ValueError("runtime-memory.config.json 의 discover.scan_roots 는 object여야 합니다.")
    if not isinstance(ignore_rules, dict):
        raise ValueError("runtime-memory.config.json 의 discover.ignore 는 object여야 합니다.")

    discovered: list[dict[str, Any]] = []
    errors: list[str] = []
    source_meta: dict[str, Any] = {}

    for raw_entry in scan_roots.values():
        if not isinstance(raw_entry, dict):
            errors.append("scan_roots 항목은 object여야 합니다.")
            continue

        kind = str(raw_entry.get("kind", "filesystem"))
        if kind == "filesystem":
            discovered.extend(iter_filesystem_surfaces(config.repo_root, raw_entry))
        elif kind == "inventory_json":
            surfaces, current_source_meta, inventory_errors = iter_inventory_surfaces(config.repo_root, raw_entry)
            discovered.extend(surfaces)
            errors.extend(inventory_errors)
            if current_source_meta:
                source_meta = current_source_meta
        else:
            errors.append(f"지원하지 않는 scan root kind 입니다: {kind}")

    surfaces: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    for surface in discovered:
        path = surface["path"]
        if path in seen_paths or is_ignored(path, ignore_rules):
            continue
        seen_paths.add(path)
        surfaces.append(surface)

    return surfaces, errors, source_meta


def build_inventory(
    mode: str,
    surfaces: list[dict[str, Any]],
    uncovered: list[dict[str, Any]],
    source_meta: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    covered_count = len(surfaces) - len(uncovered)
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "mode": mode,
        "source_meta": source_meta or {},
        "summary": {
            "scanned_surfaces": len(surfaces),
            "covered_surfaces": covered_count,
            "uncovered_surfaces": len(uncovered),
        },
        "surfaces": surfaces,
        "uncovered": uncovered,
    }


def build_text_output(mode: str, inventory: dict[str, Any], errors: list[str]) -> str:
    summary = inventory["summary"]
    lines = [
        f"runtime discovery ({mode})",
        f"- scanned: {summary['scanned_surfaces']} surfaces",
        f"- covered: {summary['covered_surfaces']}",
        f"- uncovered: {summary['uncovered_surfaces']}",
    ]

    source_meta = inventory.get("source_meta", {})
    if isinstance(source_meta, dict) and source_meta:
        source_label = source_meta.get("mode")
        if isinstance(source_label, str) and source_label:
            lines.append(f"- source: {source_label}")

    if errors:
        lines.append("- errors:")
        lines.extend(f"  - {message}" for message in errors)

    uncovered = inventory["uncovered"]
    if uncovered:
        lines.append("- uncovered surfaces:")
        lines.extend(f"  - {surface['path']}" for surface in uncovered[:20])
        if len(uncovered) > 20:
            lines.append(f"  - ... {len(uncovered) - 20} more")
    if not errors and not uncovered:
        lines.append("- status: clean")
    return "\n".join(lines)


def build_hook_output(mode: str, errors: list[str], uncovered: list[dict[str, Any]]) -> str:
    if errors:
        preview = "; ".join(errors[:4])
        return f"runtime discovery({mode}) 실패: {preview}"
    if uncovered:
        preview = ", ".join(surface["path"] for surface in uncovered[:5])
        return (
            f"runtime discovery({mode}) 실패: 미등록 runtime surface 감지 ({preview}). "
            "feature_registry 와 update_map 을 먼저 맞추세요."
        )
    return f"runtime discovery({mode}) clean"


def resolve_discovery_inventory_path(config: ProjectConfig) -> Path:
    discovery_inventory = config.paths.get("discovery_inventory")
    if isinstance(discovery_inventory, str) and discovery_inventory.strip():
        return config.resolve(discovery_inventory)

    legacy_inventory = config.paths.get("inventory")
    if isinstance(legacy_inventory, str) and legacy_inventory.strip():
        return config.resolve(legacy_inventory)

    raise ValueError("runtime-memory.config.json 의 paths.discovery_inventory 가 필요합니다.")


def run_discovery(
    config: ProjectConfig,
    mode: str,
    paths: Optional[list[str]] = None,
    write_inventory_flag: bool = False,
) -> tuple[int, str]:
    feature_registry_path = config.resolve(config.required_path("feature_registry"))
    update_map_path = config.resolve(config.required_path("update_map"))
    discovery_inventory_path = resolve_discovery_inventory_path(config)

    registry = load_json(feature_registry_path)
    update_map = load_json(update_map_path)

    raw_features = registry.get("features", [])
    if not isinstance(raw_features, list):
        return 1, "feature_registry.json 의 features 는 배열이어야 합니다."

    errors = validate_feature_registry(raw_features, collect_update_rule_ids(update_map))

    if mode == "targeted":
        if not paths:
            return 1, "targeted 모드에는 --paths 가 필요합니다."
        ignore_rules = config.discover.get("ignore", {})
        if not isinstance(ignore_rules, dict):
            ignore_rules = {}
        surfaces: list[dict[str, Any]] = []
        seen: set[str] = set()
        for raw_path in paths:
            normalized = normalize_path(raw_path)
            if not normalized or normalized in seen or is_ignored(normalized, ignore_rules):
                continue
            seen.add(normalized)
            surfaces.append({"path": normalized, "surface_type": "changed_path"})
        source_meta: dict[str, Any] = {}
    else:
        try:
            surfaces, discovery_errors, source_meta = discover_repo_surfaces(config)
        except ValueError as exc:
            return 1, str(exc)
        errors.extend(discovery_errors)

    uncovered: list[dict[str, Any]] = []
    for surface in surfaces:
        matched = collect_matched_features(surface["path"], raw_features)
        surface["matched_features"] = matched
        if not matched:
            uncovered.append(surface)

    inventory = build_inventory(mode, surfaces, uncovered, source_meta if mode == "full" else {})
    if write_inventory_flag:
        write_json(discovery_inventory_path, inventory)

    errors = unique_messages(errors)
    output = build_text_output(mode, inventory, errors)
    return (1 if errors or uncovered else 0), output
