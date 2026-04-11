---
kind: area
status: active
last_confirmed_at: 2026-04-11
sources:
  - bootstrap_assessment.md
  - repo docs/flows/flow_overview.md
  - repo docs/flows/runtime/current_runtime.md
---

# Project Loop

## Purpose

- 이 페이지는 이 프로젝트가 사용자에게 어떤 loop를 제공하는지 적는 durable page다.

## Current Understanding

- bootstrap assessment는 현재 primary loop를 web surface `web/src/app/page.tsx` -> api entry `api/main.py` -> background worker `src/automation/worker.py` 로 제안한다.
- operator는 `web/src/components/operator-console.tsx`에서 triage를 시작하고, API와 worker가 같은 runtime path를 이어받는다.
- runtime docs가 설명하지 않는 product-level reasoning과 operator-first narrative는 이 page에서 유지한다.

## Durable Rules

- 현재 runtime path truth는 runtime docs가 맡는다.
- 여기에는 "왜 이 loop가 좋은가"와 "무엇을 유지해야 하는가"를 적는다.
- detail session dump는 `current_focus.md`가 아니라 `experiments/*`나 `log.md`로 내린다.
- primary loop와 lab/admin/research lane을 섞지 않는다.

## Open Questions

- console-first triage를 primary flow에 더 직접적으로 박아야 하는가?
- external shared wiki root 예시를 fixture에 같이 보여줄 것인가?

## Deep Sources

- `../bootstrap_assessment.md`
- `../current_focus.md`
- `../product/README.md`
- `../../flows/flow_overview.md`
- `../../flows/runtime/current_runtime.md`
