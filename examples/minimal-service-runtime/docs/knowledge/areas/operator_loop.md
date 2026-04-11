---
kind: area
status: active
last_confirmed_at: 2026-04-11
sources:
  - repo docs/flows/runtime/current_runtime.md
  - experiments/2026-04-11_queue_first_scope.md
---

# Area: operator loop

## Why This Page Exists

- mixed service fixture에서 operator가 어떤 순서로 shell, API, worker를 이해해야 하는지 정리한다.

## Current Thesis

- runtime docs는 path truth를 설명하고, companion wiki는 operator가 무엇을 먼저 읽어야 하는지와 왜 그 흐름이 좋은지를 설명한다.

## Key Concepts

- local shell
- local API health
- worker runtime
- runtime vs reasoning split

## What We Believe

- mixed service에서는 하나의 화면/console에서 사람의 mental model을 먼저 고정하는 것이 좋다.
- deploy/ops integration 같은 바깥 레이어는 runtime fixture 핵심과 분리해 설명하는 편이 낫다.

## Open Questions

- operator reasoning을 decision page 중심으로 더 세게 구조화할지

## Related Decisions

- `../decisions/console_first_triage.md`

## Related Experiments

- `../experiments/2026-04-11_queue_first_scope.md`

## Source Pointers

- `../../flows/runtime/current_runtime.md`
- `../../flows/runtime/flows/local_console_shell.md`
