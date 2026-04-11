from __future__ import annotations

import argparse
from pathlib import Path

from runtime_memory_kit.bootstrap_assess import run_bootstrap_assess
from runtime_memory_kit.closeout import (
    CHECKABLE_DELIVERY_STATUSES,
    VALID_DELIVERY_STATUSES,
    run_closeout_check,
    run_closeout_mark,
    run_closeout_open,
)
from runtime_memory_kit.config import find_config, load_project_config
from runtime_memory_kit.discover import run_discovery
from runtime_memory_kit.gate import run_gate
from runtime_memory_kit.init_project import run_agent_init, run_init, run_knowledge_init, run_source_init
from runtime_memory_kit.knowledge_lint import run_knowledge_lint
from runtime_memory_kit.knowledge_search import run_knowledge_search
from runtime_memory_kit.knowledge_sync import run_knowledge_sync_metadata
from runtime_memory_kit.knowledge_targets import run_knowledge_path
from runtime_memory_kit.knowledge_verify import run_knowledge_verify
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
    init_parser.add_argument(
        "--with-knowledge-wiki",
        action="store_true",
        help="repo 안 `docs/knowledge/*` companion wiki 스켈레톤도 같이 만든다.",
    )
    init_parser.add_argument(
        "--with-raw-sources",
        action="store_true",
        help="repo 안 `raw/*` immutable source library scaffold도 같이 만든다.",
    )
    init_parser.add_argument(
        "--with-agent-stack",
        action="store_true",
        help="built-in agent memory starter도 같이 만든다.",
    )
    init_parser.add_argument(
        "--agent-stack",
        default="claude-first",
        help="초기화할 agent stack 이름",
    )

    knowledge_init_parser = subparsers.add_parser(
        "knowledge-init",
        help="LLM companion knowledge wiki 기본 뼈대를 만든다.",
    )
    knowledge_init_parser.add_argument("--target", default=".", help="knowledge wiki root. `@auto` 도 가능")
    knowledge_init_parser.add_argument("--repo-root", help="auto target 해석에 사용할 repo root")
    knowledge_init_parser.add_argument("--config", help="명시적으로 읽을 runtime-memory config 경로")
    knowledge_init_parser.add_argument("--force", action="store_true", help="기존 파일이 있어도 덮어쓴다.")

    knowledge_path_parser = subparsers.add_parser(
        "knowledge-path",
        help="repo-local docs/knowledge 또는 external shared wiki root를 해석한다.",
    )
    knowledge_path_parser.add_argument("--repo-root", help="repo root. 생략하면 cwd 기준으로 config를 찾는다.")
    knowledge_path_parser.add_argument("--config", help="명시적으로 읽을 runtime-memory config 경로")
    knowledge_path_parser.add_argument(
        "--mode",
        choices=("auto", "external", "repo-local"),
        default="auto",
        help="auto면 external shared wiki root가 있으면 우선하고, 없으면 repo-local docs/knowledge 를 쓴다.",
    )
    knowledge_path_parser.add_argument(
        "--format",
        choices=("text", "path"),
        default="text",
        help="wrapper에서 바로 쓰려면 path",
    )

    source_init_parser = subparsers.add_parser(
        "source-init",
        help="immutable raw source library 기본 뼈대를 만든다.",
    )
    source_init_parser.add_argument("--target", default=".", help="raw source root")
    source_init_parser.add_argument("--force", action="store_true", help="기존 파일이 있어도 덮어쓴다.")

    knowledge_lint_parser = subparsers.add_parser(
        "knowledge-lint",
        help="companion knowledge wiki가 giant current_focus note로 무너지지 않았는지 점검한다.",
    )
    knowledge_lint_parser.add_argument("--target", default=".", help="knowledge wiki root. `@auto` 도 가능")
    knowledge_lint_parser.add_argument(
        "--focus-max-lines",
        type=int,
        default=80,
        help="current_focus.md 최대 권장 줄 수",
    )
    knowledge_lint_parser.add_argument(
        "--stale-days",
        type=int,
        default=45,
        help="active/open durable note의 last_confirmed_at 경고 기준 일수",
    )
    knowledge_lint_parser.add_argument(
        "--inbox-max-days",
        type=int,
        default=21,
        help="raw inbox note 방치 경고 기준 일수",
    )
    knowledge_lint_parser.add_argument("--repo-root", help="config 를 읽을 repo root. 생략하면 cwd 기준으로 찾는다.")
    knowledge_lint_parser.add_argument("--config", help="명시적으로 읽을 runtime-memory config 경로")
    knowledge_lint_parser.add_argument(
        "--legacy-root",
        action="append",
        dest="legacy_roots",
        help="legacy archive lint 대상 root/file. 지정하면 config 의 knowledge.legacy_roots 를 덮어쓴다.",
    )

    knowledge_sync_parser = subparsers.add_parser(
        "knowledge-sync-metadata",
        help="durable knowledge note에 빠진 최소 metadata를 채운다.",
    )
    knowledge_sync_parser.add_argument("--target", default=".", help="knowledge wiki root. `@auto` 도 가능")
    knowledge_sync_parser.add_argument("--repo-root", help="auto target 해석에 사용할 repo root")
    knowledge_sync_parser.add_argument("--config", help="명시적으로 읽을 runtime-memory config 경로")
    knowledge_sync_parser.add_argument("--force", action="store_true", help="기존 metadata가 있어도 다시 계산한다.")

    knowledge_verify_parser = subparsers.add_parser(
        "knowledge-verify",
        help="companion knowledge wiki 기본 구조와 starter note를 검증한다.",
    )
    knowledge_verify_parser.add_argument("--target", default=".", help="knowledge wiki root. `@auto` 도 가능")
    knowledge_verify_parser.add_argument("--repo-root", help="auto target 해석에 사용할 repo root")
    knowledge_verify_parser.add_argument("--config", help="명시적으로 읽을 runtime-memory config 경로")

    knowledge_search_parser = subparsers.add_parser(
        "knowledge-search",
        help="knowledge wiki note를 가볍게 검색한다.",
    )
    knowledge_search_parser.add_argument("--target", default=".", help="knowledge wiki root. `@auto` 도 가능")
    knowledge_search_parser.add_argument("--repo-root", help="auto target 해석에 사용할 repo root")
    knowledge_search_parser.add_argument("--config", help="명시적으로 읽을 runtime-memory config 경로")
    knowledge_search_parser.add_argument("--query", required=True, help="검색할 query")
    knowledge_search_parser.add_argument(
        "--kind",
        choices=("area", "decision", "experiment", "hub", "dashboard", "index", "log", "assessment", "other"),
        help="특정 note kind만 검색한다.",
    )
    knowledge_search_parser.add_argument(
        "--status",
        choices=("active", "open", "superseded", "deprecated"),
        help="특정 metadata status만 검색한다.",
    )
    knowledge_search_parser.add_argument("--limit", type=int, default=10, help="최대 결과 수")
    knowledge_search_parser.add_argument("--include-raw", action="store_true", help="raw source note도 함께 검색한다.")
    knowledge_search_parser.add_argument("--raw-root", help="raw source root. 생략하면 target 기준으로 추론한다.")

    agent_init_parser = subparsers.add_parser(
        "agent-init",
        help="built-in agent memory starter를 프로젝트에 만든다.",
    )
    agent_init_parser.add_argument("--target", default=".", help="프로젝트 루트")
    agent_init_parser.add_argument("--stack", default="claude-first", help="agent stack 이름")
    agent_init_parser.add_argument("--list-stacks", action="store_true", help="사용 가능한 agent stack 목록만 출력한다.")
    agent_init_parser.add_argument("--force", action="store_true", help="기존 파일이 있어도 덮어쓴다.")

    bootstrap_assess_parser = subparsers.add_parser(
        "bootstrap-assess",
        help="unknown repo onboarding을 위한 knowledge root / canon / primary flow 초안을 만든다.",
    )
    bootstrap_assess_parser.add_argument("--repo-root", default=".", help="평가할 repo root")
    bootstrap_assess_parser.add_argument("--target", default="docs/knowledge", help="knowledge wiki root")
    bootstrap_assess_parser.add_argument(
        "--no-seed",
        action="store_true",
        help="bootstrap_assessment.md 만 갱신하고 starter durable note는 건드리지 않는다.",
    )
    bootstrap_assess_parser.add_argument(
        "--force-seed",
        action="store_true",
        help="starter durable note가 이미 커스터마이즈됐어도 assessment 내용으로 다시 심는다.",
    )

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

    closeout_parser = subparsers.add_parser(
        "closeout",
        help="important change/finding closeout note를 만들고 delivery lifecycle을 기록한다.",
    )
    closeout_subparsers = closeout_parser.add_subparsers(dest="closeout_command", required=True)

    closeout_open_parser = closeout_subparsers.add_parser(
        "open",
        help="experiment closeout note를 만들거나 갱신한다.",
    )
    closeout_open_parser.add_argument("--target", default=".", help="knowledge wiki root. `@auto` 도 가능")
    closeout_open_parser.add_argument("--repo-root", help="runtime-memory config 를 읽을 repo root")
    closeout_open_parser.add_argument("--config", help="명시적으로 읽을 runtime-memory config 경로")
    closeout_open_parser.add_argument("--note", help="갱신할 existing note path. target root 기준 relative path 권장")
    closeout_open_parser.add_argument("--slug", help="자동 생성 note filename slug")
    closeout_open_parser.add_argument("--title", required=True, help="note title")
    closeout_open_parser.add_argument("--problem", default="", help="Problem section에 추가할 bullet")
    closeout_open_parser.add_argument("--hypothesis", default="", help="Hypothesis section에 추가할 bullet")
    closeout_open_parser.add_argument("--change", default="", help="Change section에 추가할 bullet")
    closeout_open_parser.add_argument("--evidence", default="", help="Evidence section에 추가할 bullet")
    closeout_open_parser.add_argument("--outcome", default="", help="Outcome section에 추가할 bullet")
    closeout_open_parser.add_argument(
        "--promoted-rule",
        default="",
        help="Promoted Rule Or Rejection section에 추가할 bullet",
    )
    closeout_open_parser.add_argument(
        "--delivery-status",
        choices=sorted(VALID_DELIVERY_STATUSES),
        default="implemented_local",
        help="현재 change의 local delivery 상태",
    )
    closeout_open_parser.add_argument(
        "--deployment-status",
        choices=("unknown", "not_needed", "pending", "deployed"),
        default="unknown",
        help="현재 deployment 상태",
    )
    closeout_open_parser.add_argument(
        "--migration-status",
        choices=("unknown", "not_needed", "pending", "applied"),
        default="unknown",
        help="현재 migration 상태",
    )
    closeout_open_parser.add_argument("--paths", nargs="*", default=[], help="이 closeout과 연결된 changed paths")
    closeout_open_parser.add_argument(
        "--source",
        action="append",
        dest="sources",
        default=[],
        help="추가 sources metadata",
    )

    closeout_mark_parser = closeout_subparsers.add_parser(
        "mark",
        help="existing closeout note의 delivery lifecycle 상태를 갱신한다.",
    )
    closeout_mark_parser.add_argument("--target", default=".", help="knowledge wiki root. `@auto` 도 가능")
    closeout_mark_parser.add_argument(
        "--note",
        help="갱신할 note path. 생략하면 `--paths`와 겹치는 closeout note 전부를 갱신한다.",
    )
    closeout_mark_parser.add_argument("--repo-root", help="git HEAD 자동 해석에 사용할 repo root")
    closeout_mark_parser.add_argument("--config", help="auto target 해석에 사용할 runtime-memory config 경로")
    closeout_mark_parser.add_argument(
        "--delivery-status",
        choices=sorted(VALID_DELIVERY_STATUSES),
        help="delivery_status 를 갱신한다.",
    )
    closeout_mark_parser.add_argument(
        "--deployment-status",
        choices=("unknown", "not_needed", "pending", "deployed"),
        help="deployment_status 를 갱신한다.",
    )
    closeout_mark_parser.add_argument(
        "--migration-status",
        choices=("unknown", "not_needed", "pending", "applied"),
        help="migration_status 를 갱신한다.",
    )
    closeout_mark_parser.add_argument("--commit", help="commit SHA. `HEAD` 를 주면 repo_root 기준 현재 HEAD 를 기록한다.")
    closeout_mark_parser.add_argument("--push-ref", help="push 된 remote/ref 기록")
    closeout_mark_parser.add_argument("--deployment", help="배포 target 또는 deployment note")
    closeout_mark_parser.add_argument("--migration", help="적용한 migration id 또는 파일")
    closeout_mark_parser.add_argument("--message", help="Delivery Lifecycle section에 남길 자유 텍스트")
    closeout_mark_parser.add_argument("--paths", nargs="*", default=[], help="추가 changed paths")

    closeout_check_parser = closeout_subparsers.add_parser(
        "check",
        help="현재 변경과 연결된 closeout note 존재 여부와 delivery status를 검사한다.",
    )
    closeout_check_parser.add_argument("--target", default=".", help="knowledge wiki root. `@auto` 도 가능")
    closeout_check_parser.add_argument("--note", help="특정 note 만 검사한다.")
    closeout_check_parser.add_argument("--paths", nargs="*", default=[], help="현재 changed paths")
    closeout_check_parser.add_argument("--repo-root", help="auto target 해석에 사용할 repo root")
    closeout_check_parser.add_argument("--config", help="auto target 해석에 사용할 runtime-memory config 경로")
    closeout_check_parser.add_argument(
        "--require-delivery-status",
        choices=CHECKABLE_DELIVERY_STATUSES,
        help="요구할 최소 delivery_status",
    )
    closeout_check_parser.add_argument(
        "--format",
        choices=("text", "hook"),
        default="text",
        help="hook용 한 줄 출력을 원하면 hook",
    )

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
            with_knowledge_wiki=args.with_knowledge_wiki,
            with_raw_sources=args.with_raw_sources,
            with_agent_stack=args.with_agent_stack,
            agent_stack=args.agent_stack,
        )
        print(output)
        return status

    if args.command == "knowledge-init":
        status, output = run_knowledge_init(
            target=args.target,
            force=args.force,
            repo_root=args.repo_root,
            config_path=args.config,
        )
        print(output)
        return status

    if args.command == "knowledge-path":
        status, output = run_knowledge_path(
            repo_root=args.repo_root,
            config_path=args.config,
            mode=args.mode,
            output_format=args.format,
        )
        print(output)
        return status

    if args.command == "source-init":
        status, output = run_source_init(target=args.target, force=args.force)
        print(output)
        return status

    if args.command == "knowledge-lint":
        config = None
        if args.config or args.repo_root:
            config = load_project_config(repo_root=args.repo_root, config_path=args.config)
        else:
            try:
                config_path = find_config(Path.cwd())
            except ValueError:
                config = None
            else:
                config = load_project_config(config_path=config_path.as_posix())
        status, output = run_knowledge_lint(
            target=args.target,
            focus_max_lines=args.focus_max_lines,
            stale_days=args.stale_days,
            inbox_max_days=args.inbox_max_days,
            config=config,
            legacy_roots=args.legacy_roots,
        )
        print(output)
        return status

    if args.command == "knowledge-sync-metadata":
        status, output = run_knowledge_sync_metadata(
            target=args.target,
            repo_root=args.repo_root,
            config_path=args.config,
            force=args.force,
        )
        print(output)
        return status

    if args.command == "knowledge-verify":
        status, output = run_knowledge_verify(
            target=args.target,
            repo_root=args.repo_root,
            config_path=args.config,
        )
        print(output)
        return status

    if args.command == "knowledge-search":
        status, output = run_knowledge_search(
            target=args.target,
            query=args.query,
            kind=args.kind,
            status=args.status,
            limit=args.limit,
            include_raw=args.include_raw,
            raw_root=args.raw_root,
            repo_root=args.repo_root,
            config_path=args.config,
        )
        print(output)
        return status

    if args.command == "agent-init":
        status, output = run_agent_init(
            target=args.target,
            stack=args.stack,
            force=args.force,
            list_stacks=args.list_stacks,
        )
        print(output)
        return status

    if args.command == "bootstrap-assess":
        status, output = run_bootstrap_assess(
            repo_root=args.repo_root,
            target=args.target,
            seed=not args.no_seed,
            force_seed=args.force_seed,
        )
        print(output)
        return status

    if args.command == "closeout":
        if args.closeout_command == "open":
            status, output = run_closeout_open(
                target=args.target,
                repo_root=args.repo_root,
                config_path=args.config,
                note=args.note,
                slug=args.slug,
                title=args.title,
                problem=args.problem,
                hypothesis=args.hypothesis,
                change=args.change,
                evidence=args.evidence,
                outcome=args.outcome,
                promoted_rule=args.promoted_rule,
                delivery_status=args.delivery_status,
                deployment_status=args.deployment_status,
                migration_status=args.migration_status,
                paths=args.paths,
                sources=args.sources,
            )
            print(output)
            return status

        if args.closeout_command == "mark":
            status, output = run_closeout_mark(
                target=args.target,
                note=args.note,
                repo_root=args.repo_root,
                config_path=args.config,
                delivery_status=args.delivery_status,
                deployment_status=args.deployment_status,
                migration_status=args.migration_status,
                commit=args.commit,
                push_ref=args.push_ref,
                deployment=args.deployment,
                migration=args.migration,
                message=args.message,
                paths=args.paths,
            )
            print(output)
            return status

        if args.closeout_command == "check":
            status, output = run_closeout_check(
                target=args.target,
                note=args.note,
                paths=args.paths,
                require_delivery_status=args.require_delivery_status,
                output_format=args.format,
                repo_root=args.repo_root,
                config_path=args.config,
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
