# Agent Operating Model

## Purpose

- 사람과 LLM agent가 runtime docs와 knowledge wiki를 어떤 순서로 읽고 어디를 갱신해야 하는지 정리한다.

## Current Understanding

- 상위 정책, 반복 절차, runtime truth, durable knowledge를 한 파일에 몰면 drift가 빠르게 생긴다.
- 얇은 bridge와 명확한 read-order가 있어야 Claude/Codex/Cursor 혼합 환경에서도 같은 판단을 공유할 수 있다.

## Durable Rules

- top-level canon은 하나만 고른다. 보통 `CLAUDE.md` 또는 `AGENTS.md` 중 하나다.
- top-level canon이 아닌 다른 entry file은 얇은 bridge로 유지한다.
- 반복 절차는 tool-native skill/runbook layer에 둔다. 예: `.claude/skills/*`, `.agents/skills/*`, `docs/runbooks/*`
- runtime truth는 repo `docs/flows/runtime/*`가 맡는다.
- durable product/algorithm/experiment reasoning은 knowledge wiki가 맡는다.
- Codex/Cursor hook은 runtime required doc 계산을 하드코딩하지 말고 `rmem gate`를 호출한다.

## Open Questions

- 현재 프로젝트는 repo-local knowledge root가 맞는가, external shared wiki root가 맞는가?
- 어떤 agent stack 파일을 정본으로 둘 것인가?

## Related Decisions

- `../decisions/repo_runtime_vs_shared_knowledge.md`
- `../decisions/primary_flow_before_lab.md`
- `../decisions/single_canon_with_thin_bridges.md`

## Related Experiments

- `../experiments/agent_stack_bootstrap.md`

## Deep Sources

- repo `docs/agent_overview.md`
- `CLAUDE.md`
- agent integration docs
