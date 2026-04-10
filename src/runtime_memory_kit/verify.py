from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Optional

from runtime_memory_kit.common import collect_markdown_headings, is_relative_file_reference, load_json, normalize_path, unique_messages
from runtime_memory_kit.config import ProjectConfig


def discover_managed_runtime_docs(config: ProjectConfig) -> set[str]:
    runtime_root = config.resolve(config.required_path("runtime_root"))
    verify_settings = config.verify
    exclude_prefixes = verify_settings.get("exclude_prefixes", [])
    normalized_excludes = [
        normalize_path(value)
        for value in exclude_prefixes
        if isinstance(value, str) and value.strip()
    ]

    managed: set[str] = set()
    if not runtime_root.exists():
        return managed

    for path in runtime_root.rglob("*.md"):
        relative = normalize_path(path.relative_to(config.repo_root).as_posix())
        if any(relative.startswith(prefix) for prefix in normalized_excludes):
            continue
        managed.add(relative)
    return managed


def collect_update_map_required_docs(update_map: dict[str, Any]) -> set[str]:
    required: set[str] = set()
    for raw_path in update_map.get("always_required_docs", []):
        if isinstance(raw_path, str):
            required.add(normalize_path(raw_path))

    for raw_rule in update_map.get("rules", []):
        if not isinstance(raw_rule, dict):
            continue
        for raw_path in raw_rule.get("required_docs", []):
            if isinstance(raw_path, str):
                required.add(normalize_path(raw_path))
    return required


def load_registry(config: ProjectConfig) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    registry = load_json(config.resolve(config.required_path("verification_registry")))
    raw_documents = registry.get("documents", [])
    if not isinstance(raw_documents, list):
        raise ValueError("verification_registry.json 의 documents 는 배열이어야 합니다.")

    document_map: dict[str, dict[str, Any]] = {}
    for raw_entry in raw_documents:
        if not isinstance(raw_entry, dict):
            raise ValueError("verification_registry.json 의 documents 항목은 object여야 합니다.")
        raw_path = raw_entry.get("path")
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise ValueError("verification_registry.json 의 각 documents 항목에는 path 문자열이 필요합니다.")
        normalized = normalize_path(raw_path)
        if normalized in document_map:
            raise ValueError(f"verification_registry.json 에 중복 path가 있습니다: {normalized}")
        document_map[normalized] = raw_entry
    return registry, document_map


def parse_verified_date(raw_value: Any, path: str) -> date:
    if not isinstance(raw_value, str) or not raw_value.strip():
        raise ValueError(f"{path}: last_verified_at 이 비어 있습니다.")
    try:
        parsed = date.fromisoformat(raw_value.strip())
    except ValueError as exc:
        raise ValueError(f"{path}: last_verified_at 형식은 YYYY-MM-DD 여야 합니다.") from exc
    if parsed > date.today():
        raise ValueError(f"{path}: last_verified_at 이 미래 날짜입니다 ({parsed.isoformat()}).")
    return parsed


def resolve_scope(
    requested_paths: list[str],
    registry_documents: dict[str, dict[str, Any]],
    managed_runtime_docs: set[str],
    required_docs: set[str],
) -> list[str]:
    if requested_paths:
        return sorted({normalize_path(path) for path in requested_paths if path.strip()})
    return sorted(set(registry_documents) | managed_runtime_docs | required_docs)


def validate_sections(config: ProjectConfig, path: str, kind: str, errors: list[str]) -> None:
    section_rules = config.verify.get("section_rules", {})
    if not isinstance(section_rules, dict):
        return
    rules = section_rules.get(kind)
    if not isinstance(rules, dict):
        return

    target = config.resolve(path)
    if not target.exists():
        return
    headings = collect_markdown_headings(target)

    for section in rules.get("required", []):
        if isinstance(section, str) and section not in headings:
            errors.append(f"{path}: 필수 섹션 누락 ({section})")

    for prefix in rules.get("required_prefixes", []):
        if isinstance(prefix, str) and not any(heading.startswith(prefix) for heading in headings):
            errors.append(f"{path}: `{prefix}` 로 시작하는 섹션이 필요합니다.")


def validate_sources(config: ProjectConfig, path: str, raw_sources: Any, errors: list[str]) -> None:
    if not isinstance(raw_sources, list) or not raw_sources:
        errors.append(f"{path}: verification_sources 가 비어 있습니다.")
        return

    for raw_source in raw_sources:
        if not isinstance(raw_source, str) or not raw_source.strip():
            errors.append(f"{path}: verification_sources 에 빈 값이 있습니다.")
            continue
        normalized = normalize_path(raw_source)
        if is_relative_file_reference(normalized) and not config.resolve(normalized).exists():
            errors.append(f"{path}: verification source 경로가 존재하지 않습니다 ({normalized})")


def validate_registry_entry(
    config: ProjectConfig,
    registry: dict[str, Any],
    path: str,
    entry: dict[str, Any],
    mode: str,
    errors: list[str],
    warnings: list[str],
) -> None:
    raw_kind = entry.get("kind")
    if not isinstance(raw_kind, str) or not raw_kind.strip():
        errors.append(f"{path}: kind 가 비어 있습니다.")
        return

    kind_labels = config.verify.get("kind_labels", {})
    if not isinstance(kind_labels, dict):
        kind_labels = {}
    if raw_kind not in kind_labels:
        errors.append(f"{path}: 알 수 없는 kind 입니다 ({raw_kind}).")
        return

    target = config.resolve(path)
    if not target.exists():
        errors.append(f"{path}: 등록은 되어 있지만 파일이 존재하지 않습니다.")
        return

    validate_sections(config, path, raw_kind, errors)
    validate_sources(config, path, entry.get("verification_sources"), errors)

    try:
        verified_date = parse_verified_date(entry.get("last_verified_at"), path)
    except ValueError as exc:
        errors.append(str(exc))
        return

    raw_stale = entry.get("stale_after_days")
    defaults = registry.get("defaults", {})
    stale_defaults = defaults.get("stale_after_days", {}) if isinstance(defaults, dict) else {}
    default_stale = stale_defaults.get(raw_kind) if isinstance(stale_defaults, dict) else None

    if raw_stale is None:
        stale_after_days = default_stale
    elif isinstance(raw_stale, int) and raw_stale >= 0:
        stale_after_days = raw_stale
    else:
        errors.append(f"{path}: stale_after_days 는 0 이상의 정수여야 합니다.")
        return

    if not isinstance(stale_after_days, int) or stale_after_days < 0:
        errors.append(f"{path}: kind `{raw_kind}` 에 대한 stale 기준을 찾을 수 없습니다.")
        return

    age_days = (date.today() - verified_date).days
    if age_days > stale_after_days:
        message = (
            f"{path}: 마지막 검증일 {verified_date.isoformat()} 가 stale 기준 "
            f"{stale_after_days}일을 초과했습니다."
        )
        if mode == "full":
            errors.append(message)
        else:
            warnings.append(message)


def build_text_output(mode: str, checked_paths: list[str], errors: list[str], warnings: list[str]) -> str:
    lines = [f"runtime verifier ({mode})", f"- checked: {len(checked_paths)} docs"]
    if errors:
        lines.append("- errors:")
        lines.extend(f"  - {message}" for message in errors)
    if warnings:
        lines.append("- warnings:")
        lines.extend(f"  - {message}" for message in warnings)
    if not errors and not warnings:
        lines.append("- status: clean")
    return "\n".join(lines)


def run_verifier(config: ProjectConfig, mode: str, paths: Optional[list[str]] = None) -> tuple[int, str]:
    update_map = load_json(config.resolve(config.required_path("update_map")))
    registry, registry_documents = load_registry(config)

    managed_runtime_docs = discover_managed_runtime_docs(config)
    required_docs = collect_update_map_required_docs(update_map)
    checked_paths = resolve_scope(paths or [], registry_documents, managed_runtime_docs, required_docs)

    config_only_paths = {
        normalize_path(config.required_path("update_map")),
        normalize_path(config.required_path("verification_registry")),
    }
    raw_config_only = config.verify.get("config_only_paths", [])
    if isinstance(raw_config_only, list):
        for raw_path in raw_config_only:
            if isinstance(raw_path, str) and raw_path.strip():
                config_only_paths.add(normalize_path(raw_path))

    errors: list[str] = []
    warnings: list[str] = []

    coverage_scope = managed_runtime_docs | required_docs | config_only_paths
    for path in sorted(coverage_scope):
        target = config.resolve(path)
        if path in config_only_paths:
            if not target.exists():
                errors.append(f"{path}: 필수 config 파일이 없습니다.")
            continue
        if path not in registry_documents:
            errors.append(f"{path}: verification_registry.json 에 등록되어 있지 않습니다.")
        if not target.exists():
            errors.append(f"{path}: update_map 또는 runtime 구조에 참조되지만 파일이 없습니다.")

    for path in checked_paths:
        target = config.resolve(path)
        if path in config_only_paths:
            if not target.exists():
                errors.append(f"{path}: 필수 config 파일이 없습니다.")
            continue
        if path not in registry_documents:
            errors.append(f"{path}: verification_registry.json 에 등록되어 있지 않습니다.")
            continue
        validate_registry_entry(config, registry, path, registry_documents[path], mode, errors, warnings)

    errors = unique_messages(errors)
    warnings = unique_messages(warnings)
    return (1 if errors else 0), build_text_output(mode, checked_paths, errors, warnings)
