# Production Surface

## Purpose

- primary user/operator가 실제로 먼저 읽고 먼저 쓰는 surface를 고정하는 durable page다.

## Current Understanding

- 프로젝트에는 항상 primary flow와 secondary/lab/admin/debug flow가 같이 생기기 쉽다.
- primary flow를 먼저 고정해야 product narrative와 knowledge read-order가 흔들리지 않는다.

## Durable Rules

- primary flow를 먼저 정의하고, secondary/lab/debug surface는 뒤로 민다.
- 실험용 도구가 많아져도 `current_focus.md`와 hub read-order는 primary flow를 우선해야 한다.
- runtime docs는 실제 path truth를, 이 page는 "무엇을 먼저 보여줘야 하는가"를 맡는다.

## Open Questions

- 현재 프로젝트의 true primary surface는 무엇인가?
- 어떤 tool/admin/debug lane이 primary flow를 흐리게 만들고 있는가?

## Related Decisions

- `../decisions/primary_flow_before_lab.md`

## Related Experiments

- `../experiments/knowledge_wiki_bootstrap.md`

## Deep Sources

- 관련 runtime docs
- UI/product scratchpad
- onboarding note
