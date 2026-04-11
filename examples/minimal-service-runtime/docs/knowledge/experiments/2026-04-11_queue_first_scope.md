---
kind: experiment
status: active
last_confirmed_at: 2026-04-11
sources:
  - repo docs/flows/runtime/current_runtime.md
  - current_focus.md
---

# Experiment: 2026-04-11_queue_first_scope

## Problem

- runtime fixture만 있으면 operator workflow reasoning이 충분히 누적되지 않는다.

## Hypothesis

- runtime docs와 별개로 companion knowledge wiki를 두면 다음 세션의 LLM이 reasoning layer를 더 빨리 이어받을 수 있다.

## Change

- `docs/knowledge/*`를 추가하고 operator loop, decision, current focus를 seed 했다.
- 이후 richer starter hub와 `single_canon_with_thin_bridges` decision까지 합쳐 generic scaffold 위에서 예제를 확장했다.

## Evidence

- runtime truth와 reasoning note가 각각 다른 위치에서 읽히도록 분리됐다.

## Outcome

- mixed service fixture가 runtime-only 예제에서 runtime + knowledge + agent read-order split 예제로 확장됐다.

## Promoted Rules

- runtime truth는 runtime docs에 둔다.
- operator/product reasoning은 companion knowledge wiki에 둔다.

## Follow-up

- custom operator onboarding note나 external shared wiki root example이 생기면 `areas/*`와 `decisions/*`에 더 승격한다.
