# Philosophy Audit

이 문서는 `runtime-memory-kit`가

- `getzep/graphiti`
- Andrej Karpathy의 `LLM Wiki`

이 두 reference의 철학을 실제로 얼마나 잘 따르고 있는지 점검한 결과다.

목적은 과장된 lineage claim을 피하는 것이다.
즉 "영감을 받았다"는 말만 하는 것이 아니라,
"무엇은 실제로 구현했고 무엇은 아직 아니다"를 분리해 적는다.

## Audit Summary

짧게 요약하면:

- `LLM Wiki` 철학에는 **강하게 정렬**되어 있다.
- `Graphiti` 철학에는 **문제 설정 수준에서는 정렬**, 구현 수준에서는 **부분 정렬**이다.
- 가장 큰 intentional deviation은 `runtime docs + same-changeset gate`를 별도 core로 둔 점이다.
- `raw sources` optional lane, read-order driven entry surface, lightweight knowledge search, note-level provenance/temporal metadata는 들어갔고, 남은 큰 gap은 deeper semantic lint와 graph-native memory 쪽이다.

## Scorecard

| Reference | Current Alignment | Why |
| --- | --- | --- |
| Karpathy LLM Wiki | strong | `raw/wiki/schema` 사고방식, `index.md`, `log.md`, ingest/query/lint cadence, durable promotion 구조가 직접 반영돼 있다. |
| Graphiti | partial | provenance, evolving truth, current-vs-history 구분은 반영돼 있지만 graph engine, temporal validity window, ontology/query layer는 없다. |

## 1. Audit Against LLM Wiki

### What We Are Doing Well

- `raw sources / runtime docs / companion wiki / agent schema` split을 명시한다.
  - Karpathy의 `raw sources / wiki / schema`를 software repo에 맞게 확장한 형태다.
- raw sources를 optional이지만 first-class한 scaffold/CLI로 제공한다.
  - `rmem source-init`
  - `rmem init --with-raw-sources`
  - `raw/inbox`, `raw/sources`, `raw/assets`, `SOURCE_TEMPLATE.md`
- lightweight knowledge search를 제공한다.
  - `rmem knowledge-search`
  - file-first local markdown search
  - `current_focus`, `index`, `status` 가중치
- `index.md`, `log.md`, `current_focus.md`, explicit read-order를 entry surface로 둔다.
  - giant scratchpad 대신 hub/read-first/dashboard 패턴을 문서화한다.
- durable note에 note-level provenance / temporal metadata를 둔다.
  - `status`
  - `last_confirmed_at`
  - `sources`
  - `superseded_by`
- `schema`를 실제 운영 config로 쓴다.
  - `CLAUDE.md`, `AGENTS.md`, wiki `schema.md`, starter skill이 read-order와 update rule을 정한다.
- `index.md`와 `log.md`를 special file로 둔다.
  - knowledge starter와 example 모두 이 패턴을 따른다.
- ingest/query/lint cadence를 explicit하게 문서화했다.
  - `ingest_playbook.md`, `lint_playbook.md`, `knowledge-verify`, `knowledge-lint`
- giant scratchpad를 막기 위한 승격 규칙이 들어 있다.
  - `current_focus.md` -> `areas/*`, `decisions/*`, `experiments/*`

### Where We Are Only Partially There

- source ingest automation은 아직 가볍다.
  - `raw/*` scaffold와 기본 inbox aging lint는 생겼지만 dedupe, source existence validation, promotion health-check는 아직 얕다.
- query tooling은 들어갔지만 여전히 lightweight하다.
  - `knowledge-search`는 local markdown ranking 기반이지 semantic / graph retrieval은 아니다.
- lint는 richer해졌지만 full health-check 수준은 아니다.
  - current_focus drift, metadata, orphan, stale note, superseded link, raw inbox aging은 본다.
  - contradiction, source existence validation, claim-level conflict 검사는 아직 없다.

### Verdict

현재 `runtime-memory-kit`는
Karpathy식 `LLM Wiki`를 **구조와 운영 패턴 측면에서는 꽤 충실하게 계승**하고 있다.
다만 `source ingest automation`과 `semantic wiki maintenance`는 아직 lighter-weight하다.

## 2. Audit Against Graphiti

### What We Are Doing Well

- memory를 단순 chat log가 아니라 evolving truth 문제로 본다.
- current truth와 historical trail을 분리해 남기려 한다.
  - runtime: `current_runtime.md`, `flows/*`, `entities/*`, `runtime/log.md`, `Verification Sources`
  - knowledge: `decisions/*`, `experiments/*`, `log.md`
- provenance discipline을 강조한다.
  - runtime registry와 verification source, experiment trail, revisit signal
- branch-local current truth와 shared durable knowledge를 구분한다.
  - 이는 "what is true now"와 "what was learned over time"를 분리하는 감각과 가깝다.

### Where We Are Not Actually Graphiti-Like Yet

- graph engine가 아니다.
  - entity/relationship/fact graph를 first-class data structure로 유지하지 않는다.
- temporal validity window가 없다.
  - Graphiti식 `valid_from / valid_to / superseded_by` 같은 모델은 아직 없다.
- ontology layer가 없다.
  - typed entity/edge model이나 learned ontology는 제공하지 않는다.
- provenance도 page-level discipline이지 graph-level traceability는 아니다.
  - source-to-fact lineage를 structured graph로 query하지 않는다.

### Verdict

현재 `runtime-memory-kit`는
Graphiti를 **구현체로 계승한 것**이 아니라,
`time / provenance / evolving context`를 중요하게 보는 **철학적 reference**로 계승했다고 보는 편이 정확하다.

## 3. Important Deliberate Deviations

### Runtime Docs As A Separate Core Layer

Karpathy의 원형에는 `runtime docs`가 별도 layer로 없다.
우리는 software repo 운영 때문에 이걸 core로 뒀다.

이유:

- code change와 executable truth drift를 직접 막아야 한다.
- shared wiki는 branch-local current runtime single source가 될 수 없다.
- current state와 durable knowledge는 저장 위치보다 신뢰 범위와 cadence가 다르다.

### Hard Gate For Runtime Docs

Karpathy식 wiki는 ingest/query/lint cadence가 중심이다.
우리는 여기에 `rmem gate`를 추가했다.

이유:

- code review와 pre-push에서 runtime doc sync를 더 강하게 강제해야 하기 때문이다.

### File-First Instead Of Graph Infrastructure

Graphiti는 graph-native다.
우리는 intentionally markdown + JSON + git diff 중심이다.

이유:

- local-first adoption
- reviewability
- no-infra bootstrap
- agent/tool hook integration simplicity

### Bootstrap Assessment

unknown repo에서 LLM이 멈추지 않게
`bootstrap-assess`로 proposed root / canon / primary flow를 먼저 만든다.

이건 Karpathy나 Graphiti를 그대로 따른 것이 아니라,
실제 software onboarding friction에 대응해 추가한 layer다.

## 4. The Most Important Current Gaps

아래 네 개가 지금 가장 큰 gap이다.

1. knowledge lint가 contradiction, source existence validation, claim-level conflict 검사까지는 못 한다.
2. provenance가 note-level metadata이지 fact-level temporal model은 아니다.
3. knowledge search가 local ranking이지 semantic/graph retrieval은 아니다.
4. raw source dedupe / promotion health-check는 아직 얕다.

## 5. Suggested Next Upgrades

reference 철학에 더 가까워지려면 다음 순서가 좋다.

1. `knowledge-lint`에 contradiction / source existence validation 추가
2. note-level metadata에서 claim-level temporal model로 확장할지 결정
3. local markdown search 위에 optional semantic rerank를 올릴지 결정
4. raw source dedupe / promotion lint 추가
   - 예: 중복 source, attachment without source record

## Bottom Line

`runtime-memory-kit`는 현재:

- `LLM Wiki`에는 꽤 가깝다.
- `Graphiti`에는 철학적으로는 닿아 있지만 구현적으로는 아직 가볍다.

그래서 이 레포를 설명할 때는 다음이 가장 정확하다.

- "Graphiti와 LLM Wiki에서 영감을 받았다"
- "LLM Wiki 쪽은 운영 모델로 강하게 반영했다"
- "Graphiti 쪽은 provenance / evolving truth 철학을 가져왔지만 graph-native implementation은 아니다"
- "software repo 운영에 맞게 runtime docs, runtime gate, mixed-agent canon, bootstrap assessment, current state vs durable knowledge split, lightweight metadata/search를 추가했다"
