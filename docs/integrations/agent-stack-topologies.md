# Agent Stack Topologies

이 문서는 `runtime-memory-kit`를 Claude Code, Codex, Cursor, 또는 혼합 환경에 붙일 때
agent / skill / rule / runtime / knowledge 레이어를 어떻게 나누는지 정리한다.

핵심 원칙은 세 가지다.

- top-level canon은 하나만 고른다.
- 나머지 top-level entry는 thin bridge로 유지한다.
- runtime required doc 계산은 tool-specific rule에 복제하지 말고 `rmem gate`에 모은다.

## Shared Layers

어떤 tool 조합이든 아래 split은 같다.

| 레이어 | 역할 | 권장 위치 |
| --- | --- | --- |
| top-level canon | 상위 정책 정본 | `CLAUDE.md` 또는 `AGENTS.md` |
| procedure canon | 반복 절차 / runbook | `.claude/skills/*`, `.agents/skills/*`, `docs/runbooks/*` |
| runtime canon | 현재 clone/branch executable truth | `docs/flows/runtime/*` |
| companion knowledge wiki | durable product / algorithm / experiment / decision synthesis | `docs/knowledge/*` 또는 external shared wiki root |
| optional closeout lifecycle | 중요한 change/finding과 local/commit/push/deploy/migration trace | `experiments/*` + `rmem closeout` |
| thin bridges / reminders | 다른 tool이 같은 정본을 읽게 하는 얇은 연결 | `AGENTS.md`, `CLAUDE.md`, `.cursor/rules/*` |
| hard gate | same-changeset runtime doc sync 검사 | `rmem gate` |

## 1. Claude-first

- top-level canon: `CLAUDE.md`
- thin bridge: `AGENTS.md`
- procedure canon: `.claude/skills/*`
- runtime/knowledge split: `docs/flows/runtime/*` + `docs/knowledge/*`
- rule/reminder layer: `.cursor/rules/*`는 reminder만 맡기고 hard gate는 `rmem gate`

이 경우 `rmem agent-init --target .`이 가장 직접적인 starter다.

## 2. Codex-first

- top-level canon: `AGENTS.md`
- thin bridge: `CLAUDE.md`
- procedure canon: `.agents/skills/*`, Codex-native repo convention, 또는 `docs/runbooks/*`
- runtime/knowledge split: `docs/flows/runtime/*` + `docs/knowledge/*`
- rule/reminder layer: Cursor rule이나 wrapper script는 `rmem gate` 호출 타이밍만 설명

이 경우 `rmem agent-init --target . --stack codex-first`가 가장 직접적인 starter다.

## 3. Claude + Codex Hybrid

- 먼저 top-level canon을 하나 고른다. 보통 Claude-first면 `CLAUDE.md`, Codex-first면 `AGENTS.md`다.
- 다른 top-level entry는 canon 요약이나 pointer 정도로만 유지한다.
- runtime docs와 knowledge wiki는 두 tool이 함께 읽는 shared memory로 둔다.
- changed path 집합을 어느 tool에서 계산하든 최종 판정은 둘 다 `rmem gate`를 호출해 맞춘다.

이 구조의 목적은 `CLAUDE.md`와 `AGENTS.md`를 둘 다 장문 정본으로 키우는 drift를 막는 것이다.

## 4. Cursor Mixed

- `.cursor/rules/*`는 reminder layer다.
- hard block은 pre-push hook, deploy wrapper, repo script, CI에서 `rmem gate`로 한다.
- runtime required doc 목록을 rule 텍스트에 하드코딩하지 않는다.

## What `rmem agent-init` Is And Is Not

- `rmem agent-init`은 full constitution generator가 아니다.
- 현재 제공하는 built-in stack은 `claude-first`, `codex-first` memory starter다.
- 이 starter는 policy/procedure/runtime/knowledge read-order를 빨리 붙이기 위한 scaffold다.
- 이미 rich agent layer가 있으면 파일을 통째로 덮어쓰기보다 runtime/knowledge memory section만 merge 하는 편이 낫다.

## Recommended Adoption Order

1. top-level canon을 하나 고른다.
2. thin bridge를 만든다.
3. `rmem init`으로 runtime memory 세트를 붙인다.
4. 필요하면 `rmem init --with-knowledge-wiki` 또는 `rmem knowledge-init`으로 companion wiki를 붙인다.
5. unknown repo면 `rmem bootstrap-assess --repo-root <project-root> --target <wiki-root>`로 proposed knowledge root / canon / primary flow를 먼저 만든다.
6. Claude-first 또는 Codex-first starter가 필요하면 assessment proposal을 보고 `rmem init --with-agent-stack --agent-stack <stack>` 또는 `rmem agent-init --stack <stack>`을 사용한다.
7. wrapper, hook, CI가 모두 `rmem gate --paths <changed-paths...>`를 호출하게 맞춘다.
8. 중요한 change/finding lifecycle까지 추적할 프로젝트면 commit / push / deploy / migration wrapper에 `rmem closeout open/check/mark`를 붙인다. generic wrapper는 `mark --paths`를 기준으로 두는 편이 좋다.
9. `rmem knowledge-verify --target <wiki-root>`, `rmem knowledge-lint --target <wiki-root>`를 cadence에 넣는다.
10. 주기적으로 `rmem discover --mode full --write-inventory`, `rmem verify --mode full`을 실행한다.

## Related Docs

- `docs/integrations/claude-first-agent-stack.md`
- `docs/integrations/codex-first-agent-stack.md`
- `docs/integrations/unknown-repo-onboarding.md`
- `docs/integrations/companion-knowledge-wiki.md`
- `hooks/claude-code/README.md`
- `hooks/codex/README.md`
- `hooks/cursor/README.md`
