from __future__ import annotations

import argparse

from runtime_memory_kit.config import load_project_config
from runtime_memory_kit.discover import run_discovery
from runtime_memory_kit.gate import run_gate
from runtime_memory_kit.init_project import run_init
from runtime_memory_kit.scaffold import run_scaffold
from runtime_memory_kit.verify import run_verifier


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Config-driven runtime memory toolkit")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="프로젝트에 runtime memory 기본 뼈대를 만든다.")
    init_parser.add_argument("--target", default=".", help="초기화할 프로젝트 루트")
    init_parser.add_argument("--preset", default="react-supabase", help="초기화 preset")
    init_parser.add_argument("--list-presets", action="store_true", help="사용 가능한 preset 목록만 출력한다.")
    init_parser.add_argument("--force", action="store_true", help="기존 파일이 있어도 덮어쓴다.")

    discover_parser = subparsers.add_parser("discover", help="runtime surface coverage를 계산한다.")
    discover_parser.add_argument("--mode", choices=("targeted", "full"), required=True)
    discover_parser.add_argument("--paths", nargs="*", default=[])
    discover_parser.add_argument("--write-inventory", action="store_true")
    discover_parser.add_argument("--repo-root")
    discover_parser.add_argument("--config")

    verify_parser = subparsers.add_parser("verify", help="runtime 문서 구조와 stale 상태를 검증한다.")
    verify_parser.add_argument("--mode", choices=("minimal", "full"), required=True)
    verify_parser.add_argument("--paths", nargs="*", default=[])
    verify_parser.add_argument("--repo-root")
    verify_parser.add_argument("--config")

    gate_parser = subparsers.add_parser(
        "gate",
        help="변경 path 집합을 기준으로 runtime 문서 동기화 게이트를 검사한다.",
    )
    gate_parser.add_argument("--paths", nargs="*", default=[])
    gate_parser.add_argument("--repo-root")
    gate_parser.add_argument("--config")
    gate_parser.add_argument(
        "--format",
        choices=("text", "hook"),
        default="text",
        help="hook에서 읽기 쉬운 한 줄 출력이 필요하면 hook을 사용한다.",
    )

    scaffold_parser = subparsers.add_parser("scaffold", help="feature 기준 flow/entity 문서 초안을 만든다.")
    scaffold_parser.add_argument("--feature-id", required=True)
    scaffold_parser.add_argument("--register", action="store_true")
    scaffold_parser.add_argument("--repo-root")
    scaffold_parser.add_argument("--config")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "init":
        status, output = run_init(
            target=args.target,
            preset=args.preset,
            force=args.force,
            list_presets=args.list_presets,
        )
        print(output)
        return status

    config = load_project_config(repo_root=getattr(args, "repo_root", None), config_path=getattr(args, "config", None))

    if args.command == "discover":
        status, output = run_discovery(
            config=config,
            mode=args.mode,
            paths=args.paths,
            write_inventory_flag=args.write_inventory,
        )
        print(output)
        return status

    if args.command == "verify":
        status, output = run_verifier(config=config, mode=args.mode, paths=args.paths)
        print(output)
        return status

    if args.command == "gate":
        status, output = run_gate(config=config, paths=args.paths, output_format=args.format)
        print(output)
        return status

    if args.command == "scaffold":
        status, output = run_scaffold(config=config, feature_id=args.feature_id, register=args.register)
        print(output)
        return status

    parser.error(f"알 수 없는 command 입니다: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
