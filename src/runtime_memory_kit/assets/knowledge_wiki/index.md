# Knowledge Index

## Why This Layer Exists

- 이 폴더는 product, algorithm, experiment, decision, user intent 같은 누적형 지식을 쌓기 위한 companion wiki다.
- 현재 서비스가 어떻게 동작하는지의 canonical truth는 별도 runtime docs에 두고, 여기에는 "왜 이렇게 이해하고 있는가", "무엇을 배웠는가", "다음에 무엇을 확인해야 하는가"를 남긴다.

## Read First

1. `current_focus.md`
2. `runtime_bridge.md`
3. `product/README.md`
4. `algorithms/README.md`
5. `decisions/README.md`
6. `experiments/README.md`
7. `areas/project_loop.md`
8. `areas/production_surface.md`
9. `areas/system_contract.md`
10. `areas/agent_operating_model.md`
11. `areas/legacy_deep_notes.md`
12. `decisions/single_canon_with_thin_bridges.md`
13. `schema.md`

## Hubs

- `product/README.md`: primary user loop, product surface, operator/job-to-be-done 중심 entry
- `algorithms/README.md`: contract, model, analysis, evaluation reasoning entry
- `decisions/README.md`: active decision와 revisit signal entry
- `experiments/README.md`: scoped investigation history entry

## Page Types

- `areas/*`: product loop, system contract, agent operating model 같은 durable topic page
- `decisions/*`: 현재 채택한 판단과 revisit signal
- `experiments/*`: 날짜가 붙은 scoped investigation note
- `log.md`: ingest, query, lint, major update의 append-only timeline

## Maintenance Rules

- 새 문서를 만들기 전에 기존 `areas/*`와 hub page를 먼저 업데이트할 수 있는지 본다.
- `current_focus.md`는 짧은 dashboard로 유지하고 long-form session dump로 키우지 않는다.
- runtime topology, endpoint truth, worker path 같은 실행 구조는 runtime docs에 둔다.
- 결론이 바뀌면 관련 page를 먼저 고치고 `log.md`에 그 변화를 남긴다.
- branch-local current runtime은 knowledge wiki에 실시간 mirror하지 않는다.
- starter durable page는 disposable sample이 아니라 첫 promotion target이다.
- legacy scratchpad나 deep note가 이미 있으면 `areas/legacy_deep_notes.md`에 migration map을 만든다.
