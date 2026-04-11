# AGENTS.md

이 문서는 이 저장소의 agent 작업 규칙 정본이다.

- `CLAUDE.md`는 이 문서를 가리키는 얇은 bridge로만 유지한다.
- `.codex/rules/*.rules`는 reminder/guard layer로만 두고, 상위 정책 정본으로 키우지 않는다.
- 반복 절차는 `.agents/skills/*` 또는 프로젝트 runbook layer에 둔다.
- agent 레이어 구조 설명은 `docs/agent_overview.md`를 본다.

## Runtime Memory

- 현재 서비스가 어떻게 굴러가는지는 `docs/flows/flow_overview.md`와 `docs/flows/runtime/current_runtime.md`를 정본으로 본다.
- runtime-affecting change를 만들면 관련 `docs/flows/runtime/flows/*`, `docs/flows/runtime/entities/*`, `docs/flows/runtime/log.md`를 같이 갱신한다.
- runtime doc sync gate는 Codex rule 텍스트에 재하드코딩하지 말고 `rmem gate --paths <changed-paths...>`로 검사한다.
- 큰 변경 뒤에는 `rmem discover --mode full --write-inventory`, `rmem verify --mode full`을 실행한다.

## Companion Knowledge Wiki

- durable product / algorithm / experiment / decision synthesis는 `docs/knowledge/*` 또는 외부 shared wiki root에 둔다.
- unknown repo나 freshly bootstrapped repo에서는 `rmem bootstrap-assess --repo-root . --target <wiki-root>`로 knowledge root / primary flow / top-level canon 초안을 먼저 만든다.
- `bootstrap_assessment.md`에 low-confidence proposal이나 남은 question이 있으면 durable note를 키우기 전에 사용자에게 짧게 확인한다.
- `current_focus.md`는 짧은 dashboard로 유지하고, 장문 reasoning은 `areas/*`, `decisions/*`, `experiments/*`로 승격한다.
- 중요한 change/finding은 `experiments/*` closeout note로 남기고, 필요하면 `rmem closeout open/check/mark`로 local / commit / push / deploy / migration 상태를 이어서 기록한다.
- runtime truth를 knowledge wiki에 복사하지 않는다.
- external shared wiki root를 쓰더라도 branch-local current runtime truth는 각 clone의 repo runtime docs가 맡는다.
- knowledge wiki 구조 확인은 `rmem knowledge-verify --target <wiki-root>`, giant note drift 점검은 `rmem knowledge-lint --target <wiki-root>`로 한다.

## Agent Layer Rule

- 상위 정책 정본: `AGENTS.md`
- 반복 절차: `.agents/skills/*`
- runtime truth: `docs/flows/runtime/*`
- durable knowledge: `docs/knowledge/*` 또는 external shared wiki root
- `CLAUDE.md`, `.cursor/rules/*` 같은 다른 entry는 얇게 유지하고 runtime required doc 계산은 `rmem gate`에 위임한다.
