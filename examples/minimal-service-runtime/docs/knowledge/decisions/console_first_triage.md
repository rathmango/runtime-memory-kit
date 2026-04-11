---
kind: decision
status: active
last_confirmed_at: 2026-04-11
sources:
  - areas/operator_loop.md
  - experiments/2026-04-11_queue_first_scope.md
---

# Decision: console-first triage

## Status

- active

## Date

- 2026-04-11

## Problem

- mixed service fixture는 `web`, `api`, `worker`, `tools`가 나뉘어 있어서 사람 입장에서 어디서부터 읽어야 하는지 헷갈릴 수 있다.

## Decision

- 먼저 console shell과 current runtime을 읽게 하고, 세부 runtime path는 flow/entity docs로 내려가게 한다.

## Why This Was Chosen

- operator mental model을 먼저 맞추면 나머지 runtime surface를 이해하기 쉽다.

## Evidence

- `web/src/app/page.tsx`와 `web/src/components/operator-console.tsx`가 local operator entry surface를 형성한다.

## Revisit Signals

- console이 더 이상 primary entry point가 아니게 되면 이 결정을 다시 본다.

## Related Areas

- `../areas/operator_loop.md`

## Follow-up

- richer onboarding example이 생기면 decision page를 더 구체화한다.
