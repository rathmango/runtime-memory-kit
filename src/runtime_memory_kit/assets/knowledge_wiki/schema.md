# Knowledge Schema

## Purpose

- 이 wiki는 raw source를 그대로 쌓는 곳이 아니라, LLM과 사람이 함께 유지하는 synthesis layer다.

## Origins

- 이 구조는 Andrej Karpathy의 `LLM Wiki`가 제안한 raw sources / wiki / schema 운영 패턴에서 직접적인 영감을 받았다.
- 동시에 Graphiti가 강조하는 temporal context / provenance 관점도 받아들여, "지금 무엇이 사실인가"와 "그걸 왜 그렇게 믿는가"를 분리해 남기려 한다.
- 다만 software repo에서는 branch-local executable truth가 따로 필요하므로, `runtime-memory-kit`는 raw source와 companion wiki 사이에 `runtime docs` 레이어를 추가한다.
- `runtime-memory-kit`를 같이 쓰면 raw source library는 `rmem source-init --target raw` 또는 `rmem init --with-raw-sources`로 scaffold할 수 있다.

## Canonical Split

- raw sources: 기사, 회의록, call note, spec, 리서치 문서 같은 immutable input
- companion knowledge wiki: product, algorithm, experiment, decision의 living synthesis
- runtime docs: 현재 clone/branch service path와 side effect의 executable truth
- published snapshot (optional): clone 없이 공유할 기준 브랜치 baseline

`runtime-memory-kit`와 같이 쓰는 경우 runtime docs는 `docs/flows/runtime/*`에 두고, 이 wiki는 그 위에서 왜/무엇을 배웠는지를 축적하는 용도로 쓴다.
여러 clone/branch가 동시에 열릴 수 있으므로 이 wiki를 branch-local current runtime mirror처럼 취급하지 않는다.

## Hub Roles

- `product/README.md`
  - primary user flow, product surface, operator/job-to-be-done entry
- `algorithms/README.md`
  - model/analysis/system contract entry
- `decisions/README.md`
  - active chosen stance와 revisit signal entry
- `experiments/README.md`
  - scoped investigation timeline entry

## Page Rules

- `current_focus.md`는 짧은 dashboard다.
- `areas/*`는 durable summary page다.
- `decisions/*`는 현재 채택한 판단과 revisit signal을 적는다.
- `experiments/*`는 한 번의 시도에 대해 problem, hypothesis, change, outcome을 남긴다.
- `log.md`는 append-only다.

## Lightweight Metadata

durable note에는 최소한 아래 metadata를 둔다.

- `status`
  - `active`, `open`, `superseded`, `deprecated`
- `last_confirmed_at`
  - 마지막으로 이 note가 현재 truth와 맞는지 확인한 날짜
- `sources`
  - 이 note가 기대고 있는 source, runtime doc, experiment
- `superseded_by`
  - superseded 상태일 때 새 canon note

code-affecting experiment나 important closeout slice에는 아래 optional metadata를 추가할 수 있다.

- `delivery_status`
  - `not_started`, `implemented_local`, `committed`, `pushed`, `abandoned`
- `deployment_status`
  - `unknown`, `not_needed`, `pending`, `deployed`
- `migration_status`
  - `unknown`, `not_needed`, `pending`, `applied`
- `delivery_updated_at`
  - 마지막 lifecycle transition을 기록한 시각
- `change_paths`
  - 이 closeout이 어떤 code/doc path와 연결되는지
- `commits`, `pushes`, `deployments`, `migrations`
  - release lifecycle trace
- `runtime_rule_ids`, `required_runtime_docs`
  - runtime gate와 연결되는 update map context

## Linking Rules

- experiment는 관련 area/decision을 링크한다.
- decision은 어떤 evidence나 experiment에서 올라왔는지 링크한다.
- area는 중복 page를 늘리기보다 기존 page를 업데이트하는 쪽을 우선한다.

## Update Protocol

1. 새 source, 질문, 실험 결과를 읽는다.
2. 기존 `areas/*`나 `decisions/*`를 먼저 업데이트한다.
3. durable note의 `status`, `last_confirmed_at`, `sources` metadata를 함께 갱신한다.
4. 필요하면 새 `experiments/*` note를 만든다.
5. 중요한 runtime/product/algorithm change면 `experiments/*` note를 closeout record로 쓰고 delivery metadata를 남긴다.
6. commit / push / deploy / migration 같은 release step이 일어나면 같은 note에 lifecycle status를 갱신한다. generic wrapper는 보통 `rmem closeout mark --paths <changed-paths...>`를 쓴다.
7. 중요한 변화를 `log.md`에 남긴다.
8. runtime behavior가 바뀌었으면 companion wiki만 고치지 말고 runtime docs도 같이 갱신한다.
9. 오래된 scratchpad나 deep archive가 있으면 `areas/legacy_deep_notes.md`에 migration map을 만든다.
10. `runtime-memory.config.json` 의 `knowledge.legacy_roots`에 등록된 archive note는 current canon이 아니다. archive를 계속 덧붙여 키우지 말고 canon note로 승격한다.
11. configured legacy archive note는 상단에 `Legacy archive`, `Read first`, `Current canon link`, `Do not append here` header를 유지한다.

## Anti-Patterns

- runtime docs를 여기로 복사해서 두 군데서 정본처럼 유지하는 것
- `current_focus.md`를 giant session note로 키우는 것
- branch-local current runtime을 이 wiki에 live mirror하려는 것
- configured legacy archive note를 current canon처럼 계속 덧붙이는 것
- decision이 바뀌었는데 예전 page를 그대로 방치하는 것
- experiment 결과가 durable rule로 승격됐는데 `areas/*`에 반영하지 않는 것
- hub 없이 page를 계속 추가해 읽기 순서가 사라지는 것
- post-success `mark`가 closeout note를 다시 수정한다는 점을 무시하고 wrapper 운영 정책을 세우지 않는 것
