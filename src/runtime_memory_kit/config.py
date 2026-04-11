from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from runtime_memory_kit.common import normalize_path


CONFIG_FILENAME = "runtime-memory.config.json"

DEFAULT_SECTION_RULES: dict[str, dict[str, list[str]]] = {
    "index": {
        "required": [
            "## 읽기 순서",
            "## 현재 커버 범위",
            "## 문서 그래프",
            "## 사용 원칙",
            "## 현재 known gaps",
        ],
        "required_prefixes": [],
    },
    "current_runtime": {
        "required": [
            "## Canonical Truths",
            "## Related Docs",
            "## Known Gaps",
            "## Verification Sources",
        ],
        "required_prefixes": ["## Current Path"],
    },
    "flow": {
        "required": [
            "## 목적",
            "## Entry Conditions",
            "## Canonical Path",
            "## Reads / Writes / Side Effects",
            "## Related Entities",
            "## Known Gaps",
            "## Verification Sources",
        ],
        "required_prefixes": [],
    },
    "entity": {
        "required": [
            "## Entity Type",
            "## Role",
            "## Upstream",
            "## Downstream",
            "## Reads",
            "## Writes",
            "## Emits / Side Effects",
            "## Canonical Notes",
            "## Known Gaps",
            "## Verification Sources",
        ],
        "required_prefixes": [],
    },
    "schema": {
        "required": [
            "## 공통 원칙",
            "## 문서 타입",
            "## 업데이트 규칙",
            "## 검증 규칙",
            "## 파일 배치 규칙",
        ],
        "required_prefixes": [],
    },
    "playbook": {
        "required": [
            "## 목적",
            "## 검증 모드",
            "## 운영 원칙",
            "## 업데이트 프로토콜",
            "## 언제 어떤 모드를 쓰는가",
        ],
        "required_prefixes": [],
    },
    "discovery_playbook": {
        "required": [
            "## 목적",
            "## runtime surface 정의",
            "## discovery 모드",
            "## 운영 원칙",
            "## 새 feature 등록 프로토콜",
        ],
        "required_prefixes": [],
    },
}

DEFAULT_KIND_LABELS = {
    "root_map": "root map",
    "index": "runtime index",
    "current_runtime": "current runtime",
    "flow": "runtime flow",
    "entity": "runtime entity",
    "schema": "runtime schema",
    "log": "runtime log",
    "playbook": "verification playbook",
    "discovery_playbook": "discovery playbook",
}


@dataclass
class ProjectConfig:
    repo_root: Path
    config_path: Path
    raw: dict[str, Any]

    @property
    def paths(self) -> dict[str, str]:
        raw_paths = self.raw.get("paths", {})
        if not isinstance(raw_paths, dict):
            raise ValueError("runtime-memory.config.json 의 paths 는 object여야 합니다.")
        return {key: normalize_path(str(value)) for key, value in raw_paths.items() if isinstance(value, str)}

    @property
    def discover(self) -> dict[str, Any]:
        raw_discover = self.raw.get("discover", {})
        if not isinstance(raw_discover, dict):
            raise ValueError("runtime-memory.config.json 의 discover 는 object여야 합니다.")
        return raw_discover

    @property
    def verify(self) -> dict[str, Any]:
        raw_verify = self.raw.get("verify", {})
        if not isinstance(raw_verify, dict):
            raise ValueError("runtime-memory.config.json 의 verify 는 object여야 합니다.")
        merged = dict(raw_verify)
        section_rules = merged.get("section_rules")
        if not isinstance(section_rules, dict):
            merged["section_rules"] = DEFAULT_SECTION_RULES
        kind_labels = merged.get("kind_labels")
        if not isinstance(kind_labels, dict):
            merged["kind_labels"] = DEFAULT_KIND_LABELS
        return merged

    @property
    def knowledge(self) -> dict[str, Any]:
        raw_knowledge = self.raw.get("knowledge", {})
        if raw_knowledge is None:
            return {}
        if not isinstance(raw_knowledge, dict):
            raise ValueError("runtime-memory.config.json 의 knowledge 는 object여야 합니다.")
        return raw_knowledge

    @property
    def project_wiki(self) -> dict[str, Any]:
        raw_project_wiki = self.raw.get("project_wiki", {})
        if raw_project_wiki is None:
            return {}
        if not isinstance(raw_project_wiki, dict):
            raise ValueError("runtime-memory.config.json 의 project_wiki 는 object여야 합니다.")
        return raw_project_wiki

    def resolve(self, relative_path: str) -> Path:
        return self.repo_root / normalize_path(relative_path)

    def required_path(self, key: str) -> str:
        value = self.paths.get(key)
        if not value:
            raise ValueError(f"runtime-memory.config.json 의 paths.{key} 가 필요합니다.")
        return value


def find_config(start: Optional[Path] = None) -> Path:
    current = (start or Path.cwd()).resolve()
    if current.is_file():
        current = current.parent
    for candidate in [current, *current.parents]:
        config_path = candidate / CONFIG_FILENAME
        if config_path.exists():
            return config_path
    raise ValueError(f"{CONFIG_FILENAME} 을 찾지 못했습니다. --config 또는 --repo-root 를 지정하세요.")


def load_project_config(
    repo_root: Optional[str] = None,
    config_path: Optional[str] = None,
) -> ProjectConfig:
    if config_path:
        resolved_config_path = Path(config_path).expanduser().resolve()
    elif repo_root:
        resolved_config_path = Path(repo_root).expanduser().resolve() / CONFIG_FILENAME
    else:
        resolved_config_path = find_config()

    try:
        raw = json.loads(resolved_config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"config 파일이 없습니다: {resolved_config_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"config JSON 파싱에 실패했습니다: {resolved_config_path} ({exc})") from exc

    if not isinstance(raw, dict):
        raise ValueError("runtime-memory.config.json 최상위는 object여야 합니다.")

    repo_root_path = resolved_config_path.parent.resolve()
    return ProjectConfig(repo_root=repo_root_path, config_path=resolved_config_path, raw=raw)
