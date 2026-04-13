# Origins and Deliberate Deviations

`runtime-memory-kit`은 완전히 진공에서 설계한 레포가 아니다.
핵심 철학은 아래 두 축에서 출발했다.

- `getzep/graphiti`
  - evolving facts, provenance, temporal context를 agent memory의 핵심 문제로 본다.
- Andrej Karpathy의 `LLM Wiki`
  - raw sources / wiki / schema 구조와 ingest / query / lint 운영 루프를 제안한다.

이 문서는 `runtime-memory-kit`가 무엇을 그대로 계승했고,
어디서 의도적으로 변형했는지 설명한다.

## What We Keep From Graphiti

- memory는 단순한 chat transcript dump가 아니라, 시간이 지나며 바뀌는 사실과 그 출처를 관리하는 문제로 본다.
- "지금 무엇이 사실인가"와 "그걸 왜 그렇게 믿는가"를 분리해 남긴다.
- provenance를 잃지 않으려 한다.
  - runtime 쪽에서는 `verification_registry.json`, `Verification Sources`, `docs/flows/runtime/log.md`
  - knowledge 쪽에서는 `experiments/*`, `decisions/*`, `log.md`, durable note metadata (`status`, `last_confirmed_at`, `sources`, `superseded_by`)
- current truth와 historical trail을 동시에 보존하려 한다.
- local search도 knowledge read-order를 반영하는 lightweight query로 제공한다.
  - `rmem knowledge-search`

## What We Keep From LLM Wiki

- raw sources / maintained knowledge / schema를 분리한다.
- raw sources layer를 optional이지만 first-class한 scaffold로 둔다.
  - `rmem source-init`
  - `rmem init --with-raw-sources`
  - `raw/inbox`, `raw/sources`, `raw/assets`
- LLM이 임의 scratchpad를 키우는 대신, 명시된 schema와 read-order를 따라 wiki를 유지하게 한다.
- `index.md`와 `log.md`를 special file로 둔다.
- `current_focus.md`는 짧은 dashboard로 유지하고, 길어지는 reasoning은 durable page로 승격하게 한다.
- ingest / query / lint cadence를 explicit workflow로 둔다.
- query는 graph retrieval이 아니라 file-first `rmem knowledge-search`로 가볍게 둔다.
- 새 insight가 chat history에서 사라지지 않고 durable page로 승격되게 한다.

## Where We Deliberately Differ

### 1. We Add A Separate Runtime Layer

Karpathy의 기본 설명은 `raw sources -> wiki -> schema` 3층이다.
`runtime-memory-kit`는 software repo에 맞게 그 사이에 `runtime docs`를 별도 layer로 둔다.

- runtime docs + runtime sync gate
- companion knowledge wiki
- optional raw sources lane
- agent schema / starter

이유:

- codebase에는 branch-local executable truth가 있다.
- product reasoning과 현재 실행 path를 같은 wiki에 합치면 읽기 순서와 update rule이 흐려진다.
- 여러 clone/branch가 동시에 존재할 수 있으므로 shared wiki는 current runtime single source가 될 수 없다.
- 핵심 차이는 저장 위치보다 신뢰 범위를 분리하는 데 있다.
  - runtime docs는 "지금 동작하는 것"
  - companion knowledge는 "왜 그렇게 이해하는지 / 무엇을 다시 확인해야 하는지"

### 2. We Stay File-First Instead Of Graph-Engine-First

Graphiti는 temporal context graph engine이다.
`runtime-memory-kit`는 graph database나 ontology engine이 아니라 markdown + JSON registry toolkit이다.

이유:

- local-first로 바로 붙일 수 있어야 한다.
- Git diff / code review / pre-push gate에 바로 들어가야 한다.
- 별도 graph infrastructure 없이도 small-to-medium repo에서 바로 운용할 수 있어야 한다.
- same-changeset doc sync gate는 graph query보다 file path mapping이 더 직접적이다.

즉 Graphiti의 "time + provenance discipline"은 계승하지만,
구현 매체는 intentionally lighter-weight하게 가져간다.

### 3. We Hard-Gate Runtime Docs, Not The Entire Knowledge Wiki

Karpathy식 wiki는 broad ingest/query/lint 운영에 강하다.
하지만 software repo에서는 code change와 runtime doc change의 drift를 더 강하게 막아야 한다.

그래서 `runtime-memory-kit`는:

- runtime docs에는 `rmem gate`를 둔다.
  - required docs 계산
  - 필요한 경우 episode 요구
  - targeted discovery
  - minimal verifier
- knowledge wiki는 `knowledge-verify`, `knowledge-lint`로 운영 cadence를 둔다.

이유:

- 모든 code change를 knowledge wiki update까지 hard-block하면 운영 마찰이 너무 커진다.
- 반대로 runtime docs는 code path truth와 직접 연결되므로 same-changeset discipline이 필요하다.

### 4. We Add Bootstrap Assessment For Unknown Repos

Karpathy식 schema는 강력하지만, 처음 보는 software repo에서는
"knowledge root를 어디에 둘지", "primary flow가 무엇인지", "canon file이 무엇인지"부터 막히기 쉽다.

그래서 `rmem bootstrap-assess`를 추가했다.

- proposed knowledge root
- proposed top-level canon
- proposed starter stack
- proposed primary flow
- questions for user if needed

이유:

- unknown repo onboarding에서 LLM이 빈칸 앞에서 멈추지 않게 하려는 것
- low-confidence choice만 사람에게 짧게 확인하게 하려는 것

### 5. We Explicitly Support Mixed-Agent Canon

Karpathy의 gist는 특정 tool constitution보다 wiki 운영에 초점이 있다.
`runtime-memory-kit`는 Claude / Codex / Cursor 혼합 환경에서
`single canon + thin bridges`를 더 강하게 문서화한다.

이유:

- 실제 팀에서는 top-level agent file drift가 runtime/wiki drift보다 먼저 생기기 쉽다.
- `CLAUDE.md`와 `AGENTS.md`가 둘 다 장문 정본으로 자라는 것을 막아야 한다.

## The Short Version

`runtime-memory-kit`는:

- Graphiti에서 `temporal / provenance / evolving truth` 철학을 가져오고
- LLM Wiki에서 `raw/wiki/schema + index/log + ingest/query/lint` 운영 모델을 가져온 뒤
- software repo에서 raw source provenance가 필요할 때 붙일 수 있도록 optional `raw/*` lane을 두고
- software repo 운영에 맞게 `runtime docs`, `same-changeset gate`, `bootstrap assessment`, `mixed-agent canon`, `current state vs durable knowledge split`을 추가한 형태다.
- `index.md`, `log.md`, `current_focus.md`, explicit read-order를 entry surface로 쓰고, note-level temporal/provenance metadata와 file-first knowledge search를 추가한 형태다.

## Self-Audit Checklist

아래 중 하나라도 무너지기 시작하면 원래 철학에서 멀어지고 있다는 신호다.

- raw source 없이 wiki와 runtime docs만 자라고 있지 않은가?
- `Verification Sources`, `experiments/*`, `log.md`가 비어가면서 provenance가 약해지지 않았는가?
- runtime truth를 knowledge wiki에 복사해 shared current runtime mirror처럼 쓰고 있지 않은가?
- `current_focus.md`가 giant scratchpad로 다시 커지고 있지 않은가?
- `CLAUDE.md`와 `AGENTS.md`가 둘 다 장문 canon으로 자라고 있지 않은가?
- `rmem gate` 없이 tool-specific rule에 required doc logic를 다시 하드코딩하고 있지 않은가?

## Related Docs

- `README.md`
- `docs/integrations/philosophy-audit.md`
- `docs/integrations/companion-knowledge-wiki.md`
- `docs/integrations/agent-stack-topologies.md`
- `docs/integrations/unknown-repo-onboarding.md`
