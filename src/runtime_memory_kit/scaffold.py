from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from runtime_memory_kit.common import load_json, normalize_path, write_json
from runtime_memory_kit.config import ProjectConfig


def title_from_slug(slug: str) -> str:
    return slug.replace("-", " ").replace("_", " ")


def format_sources(sources: list[str]) -> str:
    return "\n".join(f"- {source}" for source in sources)


def build_flow_doc(feature_id: str, path: str, verification_sources: list[str]) -> str:
    title = title_from_slug(Path(path).stem)
    return f"""# Flow: {title}

## 목적

TODO: `{feature_id}`의 목적을 적는다.

## Entry Conditions

- TODO

## Canonical Path

1. TODO

## Reads / Writes / Side Effects

- reads
- TODO
- writes
- TODO
- side effects
- TODO

## Related Entities

- TODO

## Known Gaps

- TODO

## Verification Sources

{format_sources(verification_sources)}
"""


def build_entity_doc(path: str, entity_type: str, verification_sources: list[str]) -> str:
    name = title_from_slug(Path(path).stem)
    return f"""# Entity: {name}

## Entity Type

- {entity_type}

## Role

TODO

## Upstream

- TODO

## Downstream

- TODO

## Reads

- TODO

## Writes

- TODO

## Emits / Side Effects

- TODO

## Canonical Notes

- TODO

## Known Gaps

- TODO

## Verification Sources

{format_sources(verification_sources)}
"""


def ensure_doc(
    config: ProjectConfig,
    path: str,
    item: dict[str, Any],
    created: list[str],
    existing: list[str],
) -> None:
    target = config.resolve(path)
    if target.exists():
        existing.append(path)
        return

    target.parent.mkdir(parents=True, exist_ok=True)
    kind = item.get("kind")
    flow_overview_path = config.required_path("flow_overview")
    raw_sources = item.get("verification_sources")
    verification_sources = (
        raw_sources if isinstance(raw_sources, list) and raw_sources else [flow_overview_path]
    )
    if kind == "flow":
        content = build_flow_doc(str(item.get("feature_id", "")), path, verification_sources)
    elif kind == "entity":
        content = build_entity_doc(
            path,
            str(item.get("entity_type", "function")),
            verification_sources,
        )
    else:
        raise ValueError(f"지원하지 않는 scaffold kind 입니다: {kind}")

    target.write_text(content, encoding="utf-8")
    created.append(path)


def register_docs(config: ProjectConfig, paths: list[str], scaffold_map: dict[str, dict[str, Any]]) -> list[str]:
    registry_path = config.resolve(config.required_path("verification_registry"))
    registry = load_json(registry_path)
    raw_documents = registry.get("documents", [])
    if not isinstance(raw_documents, list):
        raise ValueError("verification_registry.json 의 documents 는 배열이어야 합니다.")

    existing_paths = {
        normalize_path(entry.get("path", ""))
        for entry in raw_documents
        if isinstance(entry, dict) and isinstance(entry.get("path"), str)
    }

    added: list[str] = []
    today = date.today().isoformat()
    for path in paths:
        if path in existing_paths:
            continue
        item = scaffold_map[path]
        raw_sources = item.get("verification_sources")
        sources = raw_sources if isinstance(raw_sources, list) and raw_sources else [config.required_path("flow_overview")]
        raw_documents.append(
            {
                "path": path,
                "kind": "flow" if item.get("kind") == "flow" else "entity",
                "last_verified_at": today,
                "verification_sources": sources,
            }
        )
        added.append(path)

    raw_documents.sort(key=lambda entry: normalize_path(str(entry.get("path", ""))))
    registry["documents"] = raw_documents
    write_json(registry_path, registry)
    return added


def run_scaffold(
    config: ProjectConfig,
    feature_id: str,
    register: bool = False,
) -> tuple[int, str]:
    feature_registry = load_json(config.resolve(config.required_path("feature_registry")))
    raw_features = feature_registry.get("features", [])
    if not isinstance(raw_features, list):
        return 1, "feature_registry.json 의 features 는 배열이어야 합니다."

    feature = next(
        (
            entry
            for entry in raw_features
            if isinstance(entry, dict) and entry.get("id") == feature_id
        ),
        None,
    )
    if not feature:
        return 1, f"feature_registry.json 에 `{feature_id}` feature가 없습니다."

    raw_scaffold = feature.get("scaffold", [])
    if not isinstance(raw_scaffold, list) or not raw_scaffold:
        return 1, f"{feature_id}: scaffold 항목이 비어 있습니다."

    scaffold_map: dict[str, dict[str, Any]] = {}
    for raw_item in raw_scaffold:
        if not isinstance(raw_item, dict):
            return 1, f"{feature_id}: scaffold 항목은 object여야 합니다."
        raw_path = raw_item.get("path")
        if not isinstance(raw_path, str) or not raw_path.strip():
            return 1, f"{feature_id}: scaffold 항목에는 path가 필요합니다."
        item = dict(raw_item)
        item["path"] = normalize_path(raw_path)
        item["feature_id"] = feature_id
        scaffold_map[item["path"]] = item

    created: list[str] = []
    existing: list[str] = []
    for path, item in scaffold_map.items():
        ensure_doc(config, path, item, created, existing)

    added_to_registry: list[str] = []
    if register:
        added_to_registry = register_docs(config, created, scaffold_map)

    lines = [f"runtime scaffold feature: {feature_id}", f"- created: {len(created)}"]
    lines.extend(f"  - {path}" for path in created)
    lines.append(f"- existing: {len(existing)}")
    lines.extend(f"  - {path}" for path in existing)
    if register:
        lines.append(f"- verification registry added: {len(added_to_registry)}")
        lines.extend(f"  - {path}" for path in added_to_registry)

    return 0, "\n".join(lines)
