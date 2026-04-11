# Single Canon With Thin Bridges

## Context

- Claude, Codex, Cursor를 같이 쓰기 시작하면 `CLAUDE.md`, `AGENTS.md`, rule file, skill file이 각자 장문 정본으로 커지기 쉽다.
- 그렇게 되면 runtime docs와 knowledge wiki가 있어도 agent layer에서 먼저 drift가 난다.

## Decision

- top-level policy canon은 하나만 고른다. 보통 `CLAUDE.md` 또는 `AGENTS.md` 중 하나다.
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
- project-specific compliance 요구로 tool별 top-level policy를 따로 가져가야 할 때
