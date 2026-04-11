# Agent Overview

## Why This Doc Exists

- 이 문서는 agent 문서 레이어와 memory update 위치를 설명하는 human-facing map이다.
- 운영 정본은 `AGENTS.md`, `.agents/skills/*`, runtime docs, knowledge wiki다.

## Read First

1. `AGENTS.md`
2. 관련 `.agents/skills/*`
3. `docs/knowledge/bootstrap_assessment.md` if present
4. `docs/flows/flow_overview.md`
5. `docs/flows/runtime/current_runtime.md`
6. `docs/knowledge/index.md` 또는 external knowledge wiki root의 `index.md`

## Agent Layers

- policy canon
  - 위치: `AGENTS.md`
  - 역할: 항상 적용되는 상위 작업 원칙
- procedure canon
  - 위치: `.agents/skills/*`
  - 역할: 반복 가능한 절차와 검증 방법
- Claude bridge
  - 위치: `CLAUDE.md`
  - 역할: Claude가 같은 정본을 읽게 하는 얇은 진입점
- Codex reminder / guard
  - 위치: `.codex/config.toml`, `.codex/rules/*`
  - 역할: 정본 위치와 실행 타이밍을 기억시키는 보조 레이어
- runtime canon
  - 위치: `docs/flows/runtime/*`
  - 역할: 현재 clone/branch runtime truth
- companion knowledge wiki
  - 위치: `docs/knowledge/*` 또는 external shared wiki root
  - 역할: durable product / algorithm / experiment / decision synthesis

## Where A Change Belongs

- 상위 정책이면 `AGENTS.md`
- 반복 절차면 `.agents/skills/*`
- 현재 runtime 구조 설명이면 `docs/flows/runtime/*`
- durable product/algorithm reasoning이면 knowledge wiki
- giant scratchpad나 archive migration이면 `docs/knowledge/areas/legacy_deep_notes.md`를 먼저 만든다

## Runtime + Knowledge Rule

- runtime truth는 repo docs에 둔다.
- knowledge wiki는 branch-local current runtime mirror가 아니라 durable synthesis다.
- same-changeset hard gate는 runtime docs에 적용하고, knowledge wiki는 ingest/query/lint cadence로 운영한다.
- 중요한 change/finding을 release lifecycle까지 추적하고 싶으면 knowledge wiki의 `experiments/*` closeout note와 `rmem closeout`을 같이 쓴다.
- generic commit / push / deploy / migration wrapper는 보통 `rmem closeout check --paths ...`와 `rmem closeout mark --paths ...`를 쓴다. `mark --paths`는 wrapper가 note path를 몰라도 되게 해준다.
- post-success `mark`는 closeout note를 다시 쓰므로 working tree에 note가 modified 상태로 남을 수 있다.
- unknown repo onboarding에서는 `rmem bootstrap-assess`로 proposed knowledge root / canon / primary flow를 먼저 만든다.
