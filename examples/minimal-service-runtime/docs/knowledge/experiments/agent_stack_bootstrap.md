---
kind: experiment
status: active
last_confirmed_at: 2026-04-11
sources:
  - areas/agent_operating_model.md
  - repo docs/agent_overview.md
---

# Agent Stack Bootstrap

## Problem

- runtime docs와 knowledge wiki를 붙여도 agent stack read-order가 없으면 사람이든 LLM이든 다시 giant scratchpad로 돌아가기 쉽다.

## Hypothesis

- 최소한의 `CLAUDE.md`, `AGENTS.md`, skill/runbook, rule/example layer를 같이 두면 같은 runtime/knowledge split을 더 일관되게 유지할 수 있다.

## Change

- built-in agent memory starter를 추가한다.
- starter stack은 `claude-first`, `codex-first` 같은 top-level canon choice를 반영한다.
- broader mixed-agent guidance에서는 `single canon + thin bridges` 원리를 기본값으로 둔다.
- runtime truth는 repo runtime docs에, durable reasoning은 knowledge wiki에 남기게 한다.
- Codex/Cursor integration은 `rmem gate`를 호출하는 얇은 패턴으로 유지한다.

## Evidence

- agent stack read-order가 없으면 runtime docs와 knowledge wiki가 모두 있어도 어느 쪽을 먼저 업데이트해야 하는지 흐려지기 쉽다.
- 얇은 bridge와 명확한 canon split이 있으면 mixed agent 환경 drift를 줄이기 쉽다.

## Outcome

- 프로젝트 bootstrap 직후에도 agent가 읽을 policy/procedure/runtime/knowledge lane이 더 또렷해진다.

## Promoted Rule Or Rejection

- runtime required doc 계산은 hook에 하드코딩하지 말고 `rmem gate`에 위임한다.
- top-level canon은 하나만 고르고, 나머지 top-level entry는 얇은 bridge로 둔다.
- agent stack scaffold는 starter일 뿐이며, 기존 정본이 있으면 그 파일을 덮어쓰는 대신 memory section만 합친다.
