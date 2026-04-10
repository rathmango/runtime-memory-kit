from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def normalize_path(path: str) -> str:
    return path.strip().replace("\\", "/")


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"필수 파일이 없습니다: {path.as_posix()}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON 파싱에 실패했습니다: {path.as_posix()} ({exc})") from exc

    if not isinstance(data, dict):
        raise ValueError(f"최상위 JSON은 object여야 합니다: {path.as_posix()}")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unique_messages(messages: list[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for message in messages:
        if message in seen:
            continue
        seen.add(message)
        unique.append(message)
    return unique


def collect_markdown_headings(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.lstrip().startswith("#")]


def is_relative_file_reference(value: str) -> bool:
    lowered = value.lower()
    if lowered.startswith("http://") or lowered.startswith("https://"):
        return False
    if lowered.startswith("command:"):
        return False
    if "/" in value:
        return True
    return lowered.endswith((".md", ".json", ".py", ".ts", ".tsx", ".js", ".mjs"))

