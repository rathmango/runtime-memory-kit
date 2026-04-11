---
kind: area
status: active
last_confirmed_at: 2026-04-11
sources:
  - current_focus.md
  - log.md
---

# Legacy Deep Notes

## Why This Page Exists

- 이미 존재하던 scratchpad, deep note, archive를 새 wiki 구조로 옮길 때 migration map이 필요하다.
- 이 page가 없으면 다시 giant `current_focus.md`나 hidden deep note가 primary canon처럼 쓰이기 쉽다.

## Status Legend

- `promoted`: 먼저 읽어야 할 durable page가 있다.
- `partially_promoted`: 핵심 rule은 올라왔지만 raw detail은 legacy note에 더 있다.
- `archive_only`: historical source로만 둔다.

## How To Use

1. 기존 deep note 이름을 적는다.
2. 현재 status를 표시한다.
3. 먼저 읽어야 할 promoted destination을 링크한다.
4. 새 reasoning을 legacy note에 계속 붙이지 않는다.

## When Lint Is Enabled

- `runtime-memory.config.json` 의 `knowledge.legacy_roots`에 등록된 archive note는 `rmem knowledge-lint`가 상단 archive header를 검사한다.
- required header는 `Legacy archive`, `Read first`, `Current canon link`, `Do not append here` 네 섹션이다.
- `Current canon link`는 현재 knowledge root 안 canon note를 실제로 가리켜야 한다.

## Starter Rows

- `legacy/current_intent.md`
  - status: `archive_only`
  - read first: `../current_focus.md`, `../log.md`, relevant `areas/*`, `decisions/*`, `experiments/*`
- `legacy/algorithms/*.md`
  - status: `partially_promoted`
  - read first: `../algorithms/README.md`
- `legacy/experiments/*.md`
  - status: `partially_promoted`
  - read first: `../experiments/README.md`
