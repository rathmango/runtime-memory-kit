---
kind: area
status: active
last_confirmed_at: 2026-04-11
sources:
  - bootstrap_assessment.md
  - repo docs/flows/runtime/current_runtime.md
---

# Production Surface

## Purpose

- primary user/operator가 실제로 먼저 읽고 먼저 쓰는 surface를 고정하는 durable page다.

## Current Understanding

- bootstrap assessment는 현재 primary surface를 `web/src/app/page.tsx`, `api/main.py`, `src/automation/worker.py` 로 제안한다.
- secondary/admin/debug 후보는 `none detected yet` 다.
- primary flow를 먼저 고정해야 product narrative와 knowledge read-order가 흔들리지 않는다.

## Durable Rules

- primary flow를 먼저 정의하고, secondary/lab/debug surface는 뒤로 민다.
- 실험용 도구가 많아져도 `current_focus.md`와 hub read-order는 primary flow를 우선해야 한다.
- runtime docs는 실제 path truth를, 이 page는 "무엇을 먼저 보여줘야 하는가"를 맡는다.

## Open Questions

- Shared wiki signals were found. If the team wants a shared external root, confirm that path and rerun `rmem bootstrap-assess --target <shared-root>`.

## Related Decisions

- `../decisions/primary_flow_before_lab.md`

## Related Experiments

- `../experiments/knowledge_wiki_bootstrap.md`

## Deep Sources

- `../bootstrap_assessment.md`
- `../../flows/runtime/current_runtime.md`
