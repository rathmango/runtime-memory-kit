from __future__ import annotations

from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Iterable


@dataclass
class InitResult:
    created: list[str]
    overwritten: list[str]
    skipped: list[str]


def available_presets() -> list[str]:
    presets_root = files("runtime_memory_kit") / "assets" / "presets"
    names: list[str] = []
    suffix = ".runtime-memory.config.json"
    for child in presets_root.iterdir():
        if not child.is_file():
            continue
        if not child.name.endswith(suffix):
            continue
        names.append(child.name[: -len(suffix)])
    return sorted(names)


def iter_asset_files(root, prefix: Path = Path()) -> Iterable[tuple[Path, object]]:
    for child in root.iterdir():
        next_prefix = prefix / child.name
        if child.is_dir():
            yield from iter_asset_files(child, next_prefix)
        else:
            yield next_prefix, child


def copy_default_assets(target_root: Path, force: bool) -> InitResult:
    assets_root = files("runtime_memory_kit") / "assets" / "default"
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


def write_preset_config(target_root: Path, preset: str, force: bool, result: InitResult) -> None:
    preset_name = f"{preset}.runtime-memory.config.json"
    asset_path = files("runtime_memory_kit") / "assets" / "presets" / preset_name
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


def run_init(target: str, preset: str, force: bool = False, list_presets: bool = False) -> tuple[int, str]:
    presets = available_presets()
    if list_presets:
        lines = ["available runtime-memory presets"]
        lines.extend(f"- {name}" for name in presets)
        return 0, "\n".join(lines)

    if preset not in presets:
        lines = [f"지원하지 않는 preset 입니다: {preset}", "available presets:"]
        lines.extend(f"- {name}" for name in presets)
        return 1, "\n".join(lines)

    target_root = Path(target).expanduser().resolve()
    target_root.mkdir(parents=True, exist_ok=True)
    result = copy_default_assets(target_root, force=force)
    write_preset_config(target_root, preset=preset, force=force, result=result)

    lines = [f"runtime memory init", f"- target: {target_root.as_posix()}", f"- preset: {preset}"]
    lines.append(f"- created: {len(result.created)}")
    lines.extend(f"  - {path}" for path in result.created)
    lines.append(f"- overwritten: {len(result.overwritten)}")
    lines.extend(f"  - {path}" for path in result.overwritten)
    lines.append(f"- skipped: {len(result.skipped)}")
    lines.extend(f"  - {path}" for path in result.skipped)
    return 0, "\n".join(lines)
