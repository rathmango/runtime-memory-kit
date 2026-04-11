---
kind: decision
status: active
last_confirmed_at: 2026-04-11
sources:
  - bootstrap_assessment.md
  - areas/agent_operating_model.md
  - repo docs/agent_overview.md
---

# Single Canon With Thin Bridges

## Context

- Claude, Codex, Cursor를 같이 쓰기 시작하면 `CLAUDE.md`, `AGENTS.md`, rule file, skill file이 각자 장문 정본으로 커지기 쉽다.
- bootstrap assessment는 현재 top-level canon으로 `CLAUDE.md`, starter stack으로 `claude-first` 를 제안한다.

## Decision

- top-level policy canon은 하나만 고른다.
- 현재 working default는 `CLAUDE.md` 다.
- 나머지 top-level entry는 얇은 bridge나 reminder로 유지한다.
- runtime required doc 계산은 tool-specific rule 텍스트에 복제하지 말고 `rmem gate`에 위임한다.
- runtime truth와 durable knowledge는 agent top-level file이 아니라 공용 repo docs와 knowledge wiki에 남긴다.

## Why

- 단일 canon이 있어야 mixed-agent 환경에서도 상위 정책 drift를 줄일 수 있다.
- thin bridge 구조가 아니면 같은 규칙이 여러 파일에서 조금씩 다르게 자라기 쉽다.
- runtime/knowledge split까지 agent top-level file로 끌어올리면 다시 giant constitution 문제가 생긴다.

## Revisit Signals

- 실제 팀이 단일 tool만 쓰게 되어 bridge 자체가 필요 없어질 때
- 특정 tool의 native skill/runbook layer가 top-level canon보다 더 안정적인 정본이 될 때
- bootstrap assessment의 low-confidence canon proposal이 실제 team convention과 다르게 확인될 때
