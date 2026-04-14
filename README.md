# runtime-memory-kit

`runtime-memory-kit`은 코드베이스의 runtime surface를 문서화하고 drift를 점검하기 위한 설정 중심 툴킷이다.
작업이 끝난 뒤 기록만 남기는 도구가 아니라, 작업 전에 current truth를 읽고 다음 변경 범위를 정하게 만드는 read-first operating model을 함께 제공한다.

## Philosophy

소프트웨어 팀은 생각보다 자주 같은 깨달음을 두 번 얻는다. 한 번은 문제를 풀 때, 또 한 번은 그 기억과 맥락이 사라진 뒤 다시 처음부터 추론할 때다. 회의에서 정리한 판단, 디버깅 끝에 얻은 확신, 실험이 남긴 교훈은 채팅 로그와 임시 문서와 사람의 머릿속에 흩어진 채 쉽게 사라진다. 시간이 지나면 팀은 같은 시스템을 다시 이해하기 위해 같은 질문을 반복하고, 새로운 사람과 새로운 에이전트는 이미 지불했던 추론 비용을 다시 지불하게 된다. `runtime-memory-kit`는 바로 그 반복 비용을 줄이기 위해 만들어졌다.

이 프로젝트는 memory를 대화를 오래 저장하는 기술로 보지 않는다. 여기서 memory는 한 프로젝트가 지금 무엇을 사실로 취급하는지, 그 사실이 어떤 근거 위에 서 있는지, 그리고 언제 다시 확인해야 하는지를 알려 주는 lightweight signal까지 남기는 운영 구조에 가깝다. 좋은 memory는 말을 많이 보관하는 것이 아니라, 다음 사람과 다음 모델이 같은 출발선에서 다시 시작할 수 있게 만드는 것이다. 그래서 이 툴킷은 chat history를 늘리는 대신 canon, provenance, revisit signal, read-order를 분명히 하는 쪽을 택한다.

이 철학은 완전히 진공에서 나온 것이 아니다. 문제 설정 자체는 Graphiti가 강조하는 `temporal context`, `provenance`, `evolving truth`의 감각과 닿아 있고, 운영 구조는 Karpathy의 `LLM Wiki`가 보여 준 `raw/wiki/schema`, `index.md`, `log.md`, `ingest/query/lint` 패턴에서 직접적인 영감을 받았다. 다만 `runtime-memory-kit`는 graph-native memory engine을 만들려는 것이 아니라, software repo 운영에 맞게 이 감각을 file-first로 꺾은 프로젝트다. 그래서 graph query나 ontology보다 git diff, reviewability, branch-local truth, same-changeset sync를 더 앞에 둔다.

그 결과 core는 `runtime docs + runtime sync gate`에 있다. 그리고 프로젝트 성격에 따라 raw provenance가 중요하면 `raw/*`를 first-class optional lane으로 붙이고, durable reasoning이 중요하면 companion knowledge wiki를 붙이며, mixed-agent 환경이면 agent starter와 thin bridge를 함께 붙인다. 즉 이 툴킷의 핵심은 "문서를 많이 만든다"가 아니라, 어떤 종류의 사실을 어떤 레이어에서 다뤄야 하는지를 분명히 하는 operating model에 있다.

특히 이 프로젝트가 current state와 durable knowledge를 분리하는 것은 실제 차별점 중 하나다. runtime docs는 지금 이 clone과 branch에서 실제로 동작하는 truth를 맡고, companion knowledge wiki는 그 사실에 얹힌 decision, experiment, product reasoning, revisit signal을 맡는다. current state는 코드와 함께 자주 바뀌고, durable knowledge는 더 느린 주기로 축적된다. 이 둘을 같은 문서와 같은 강도로 관리하면 둘 다 흐려지기 쉽다. 무엇이 현재 사실이고 무엇이 해석인지 경계가 무너지고, shared reasoning 문서가 current runtime mirror처럼 오염되기 시작한다. 그래서 이 프로젝트는 동일한 내용을 두 곳에서 동시에 "현재 정본"처럼 관리하지 않는다. 실행 truth는 repo-local runtime docs에 남기고, 이유와 학습은 companion knowledge 쪽으로 밀어 넣는다.

이 분리의 핵심은 저장 위치가 아니라 신뢰 범위다. runtime docs는 "지금 동작하는 것"을, companion knowledge는 "왜 그렇게 이해하는지"와 "무엇을 다시 확인해야 하는지"를 맡는다. shared wiki가 cross-project visibility나 durable synthesis를 담는 데에는 적합할 수 있어도, 여러 checkout과 branch가 동시에 존재하는 상황에서 branch-local runtime truth의 single source가 되기는 어렵다. 그래서 `runtime-memory-kit`는 shared knowledge를 허용하되, current runtime truth는 계속 repo runtime docs가 맡게 만드는 쪽을 택한다. 이 경계가 흐려지면 위키는 더 풍부해질지 몰라도, 무엇을 지금 믿어야 하는지는 더 불분명해진다.

이 구조는 사람과 LLM이 문맥에 진입하는 방식에도 직접 영향을 준다. `index.md`와 `log.md`는 special file로 다루고, `current_focus.md`는 짧은 dashboard entry로 둔다. runtime 쪽에서는 `flow_overview.md`, `docs/flows/runtime/index.md`, `docs/flows/runtime/current_runtime.md`가 current truth로 진입하는 기본 경로를 이루고, knowledge 쪽에서는 `index.md`와 hub page가 durable note의 읽기 순서를 잡는다. `log.md`는 ingest, query, lint, major update, 중요한 변화의 append-only timeline을 남기고, `current_focus.md`는 다음 세션이 어디서 이어받아야 하는지를 짧게 요약한다. 이 구조의 목적은 토큰을 아낀다고 약속하는 것이 아니라, giant scratchpad를 피하고 불필요한 재탐색과 잘못된 문맥 진입을 줄이는 데 있다. 즉 "문서를 더 많이 읽게 하는 구조"가 아니라 "무엇을 먼저 읽고 무엇을 나중에 읽어야 하는지"를 분명히 하는 구조다.

특히 `current_focus.md`를 짧게 유지하고, 길어지는 reasoning을 `areas/*`, `decisions/*`, `experiments/*`로 승격시키는 규칙은 이 프로젝트의 중요한 운영 감각이다. 임시 메모는 빠르게 쓰기 좋지만, 계속 길어지면 current truth, todo, reasoning, history가 한 곳에 뒤섞인다. 그러면 사람도 LLM도 무엇을 먼저 읽어야 하는지 판단하기 어려워지고, 결국 거대한 scratchpad가 사실상 정본처럼 동작하기 시작한다. `runtime-memory-kit`는 이런 상태를 anti-pattern으로 보고, 짧은 dashboard와 durable page 승격을 통해 읽기 비용과 정본 충돌을 줄이려 한다. 이것 역시 자동 지능이라기보다 운영 질서에 가깝다.

구현 매체도 의도적으로 file-first를 택했다. 이 프로젝트는 graph-native memory engine이나 ontology 인프라를 먼저 세우기보다, markdown과 JSON을 git diff로 읽고 코드 리뷰에 올리고 막히면 손으로 바로 고칠 수 있는 구조를 우선한다. 그 덕분에 별도 인프라 없이도 local-first로 기존 repo에 붙일 수 있고, hook, wrapper, CI와도 직접 연결하기 쉽다. `runtime-memory-kit`가 path 기반 registry와 gate를 중심에 두는 것도 같은 이유다. 이 선택은 더 깊은 graph query와 fact-level temporal model 일부를 포기하는 대신, reviewability와 maintainability를 얻기 위한 것이다.

또 이 툴킷은 unknown repo에서 agent가 빈칸 앞에서 멈추지 않게 하려 한다. `bootstrap-assess`는 top-level canon, knowledge root, starter stack, primary flow를 먼저 제안하고, 불확실하거나 override 가능성이 큰 항목만 짧게 확인하게 만든다. mixed-agent 환경에서도 같은 이유로 single canon과 thin bridges를 강조한다. `CLAUDE.md`, `AGENTS.md`, rule 파일이 모두 장문 정본으로 자라기 시작하면 코드보다 먼저 instruction drift가 나기 때문이다. 좋은 assistant는 모든 답을 이미 알고 있는 존재가 아니라, 먼저 workable한 frame을 제안하고 uncertainty가 높은 지점만 짧게 묻는 존재라는 철학이 여기에 들어 있다.

운영 원칙도 선택적으로 엄격하다. `runtime-memory-kit`는 모든 knowledge를 hard gate하지 않는다. 대신 code path truth와 직접 연결되는 runtime docs에만 same-changeset discipline을 강하게 두고, `rmem gate`로 필요한 runtime 문서, 필요한 경우 episode 문서, 그리고 해당 문서의 최소 검증 상태까지 같은 변경셋에서 확인한다. 여기에 `discover`는 아직 registry에 올라오지 않은 runtime surface를 드러내고, `verify`는 구조, section, verification source, stale 상태를 점검한다. 중요한 change/finding을 더 오래 추적해야 하는 프로젝트라면 `closeout`으로 local 구현, commit, push, deploy, migration lifecycle까지 같은 durable note 안에서 이어서 남길 수도 있다. 반면 companion knowledge wiki는 `knowledge-verify`, `knowledge-lint`, search, 승격 규칙 같은 cadence로 운영한다. 이는 knowledge가 덜 중요해서가 아니라, 실제 운영에서 가장 비싼 drift가 executable truth 쪽에서 발생하기 때문이다. 모든 것을 같은 강도로 막기보다, 가장 비싼 곳에 엄격함을 집중하는 것이 이 프로젝트의 방식이다.

물론 이 설계에는 trade-off가 있다. `runtime-memory-kit`는 graph-native memory가 아니고, claim-level contradiction detection이나 완전한 자동 구조화도 제공하지 않는다. 현재 `knowledge-search`는 lightweight local markdown ranking에 가깝고, `knowledge-lint` 역시 contradiction나 claim-level source validation까지 다루지는 않는다. `agent-init`도 full constitution generator가 아니라 starter scaffold에 가깝다. shared wiki를 current runtime mirror로 만들지도 않고, 모든 code change마다 모든 knowledge update를 강제하지도 않는다. 대신 이 프로젝트는 사람이 리뷰하고 수정할 수 있는 범위에서, 반복 설명, 재탐색, 정본 충돌, mixed-agent drift 같은 실제 운영 비용을 먼저 줄이려 한다.

그래서 이 도구를 설명할 때는 "또 하나의 문서 시스템"이라고만 말하는 것보다, "generic wiki보다 repo operating model에 가깝다"라고 말하는 편이 더 정확하다. 이 프로젝트가 제공하려는 것은 단순한 보관함이 아니라, current truth와 durable knowledge를 분리하고, 원본 provenance를 필요할 때 붙이며, 사람이든 LLM이든 같은 entry surface와 read-order로 맥락에 진입하게 만드는 질서다. 더 많은 자동화를 약속하지는 않지만, 같은 질문을 반복하게 만드는 기억 손실과 문맥 drift를 줄이는 데에는 분명한 구조를 제공한다.

정확히 무엇을 계승했고 어디서 의도적으로 달라졌는지는 아래 문서를 본다.

- `docs/integrations/origins-and-deviations.md`
- `docs/integrations/philosophy-audit.md`

## What This Repository Actually Gives You

이 레포는 위 철학을 실제 repo 운영에 꽂을 수 있는 최소 operating model을 file-first로 제공한다.

그 결과로 구조는 아래처럼 나온다.

- `raw/*`
  - immutable input과 provenance lane
- `docs/flows/runtime/*`
  - 현재 clone/branch에서 실제로 실행되는 truth
- `docs/knowledge/*`
  - product / algorithm / experiment / decision synthesis
- `CLAUDE.md` / `AGENTS.md` + skill layer
  - mixed-agent read-order와 update rule

핵심은 단순 scaffold가 아니라:

- `rmem gate`
- `rmem closeout`
- `rmem knowledge-path`
- `rmem knowledge-lint`
- `rmem knowledge-search`
- `rmem bootstrap-assess`

를 같이 제공해서 LLM과 사람이 giant scratchpad 없이 같은 구조를 유지하게 하는 데 있다.

## 목표

- 프로젝트별 `flow_overview`, `runtime/current_runtime`, `flows/*`, `entities/*` 같은 문서 구조를 빠르게 부트스트랩한다.
- 새 runtime surface가 문서 없이 들어오는지를 `discover`로 잡는다.
- 문서 구조, registry, stale 상태를 `verify`로 점검한다.
- feature 단위 flow/entity 초안을 `scaffold`로 생성한다.
- 변경 path 집합을 기준으로 같은 변경셋에 필요한 runtime 문서가 들어왔는지를 `gate`로 검사한다.
- 중요한 change/finding을 experiment closeout note로 남기고 delivery lifecycle을 `closeout`으로 기록한다.

## Agent-Driven Adoption

- 특별한 트리거워드가 필요한 구조는 아니다. 사용자가 `runtime_memory_kit 적용해줘`, `runtime memory bootstrap 해줘`, `이 레포처럼 붙여줘`, `rmem 세팅해줘`처럼 말하면 adoption request로 해석한다.
- adoption request를 받으면 agent는 기본값을 추론하고 실제 scaffold / bootstrap / verify까지 진행한다.
- 사용자가 `계획만`, `설계만`, `초안만`을 명시한 경우에만 분석 단계에서 멈춘다.

## Adoption Defaults

- preset
  - repo가 React + Supabase 형태로 보이면 `react-supabase`
  - 그 외는 `generic-service`
- agent stack
  - Codex 계열 환경이면 `codex-first`
  - Claude 계열 환경이면 `claude-first`
  - 사용자가 명시한 stack이 있으면 그것을 우선한다.
- knowledge target
  - 외부 shared wiki signal이 명확하지 않으면 repo-local `docs/knowledge`
  - shared wiki signal이 있으면 `rmem knowledge-path --repo-root .` 또는 명시 target 사용
- raw source library
  - `raw/*`는 optional이다.
  - 사용자가 raw ingest lane까지 원하면 `--with-raw-sources` 또는 `rmem source-init --target raw`를 추가한다.
- execution scope
  - 사용자가 별도 제한을 두지 않으면 파일 생성, bootstrap assessment, inventory/verify 실행, 마지막 요약까지 포함한다.

## Canonical Adoption CLI

- 문서 기본 표기는 설치된 CLI alias인 `rmem ...` 기준이다.
- 필요하면 같은 명령을 `python3 -m runtime_memory_kit ...`로 실행해도 된다.
- 프로젝트 wrapper가 있으면 wrapper를 canonical entry로 써도 된다.

### 기본 bootstrap 순서

```bash
rmem init --target . --preset <preset> --with-knowledge-wiki --with-agent-stack --agent-stack <stack>
rmem bootstrap-assess --repo-root . --target <wiki-root>
rmem discover --mode full --write-inventory
rmem verify --mode full
```

### 선택적 보조 명령

```bash
rmem knowledge-path --repo-root .
rmem source-init --target raw
rmem init --list-presets
rmem agent-init --list-stacks
```

## Recommended Agent Prompt

아래 프롬프트를 쓰면 adoption 해석이 가장 덜 흔들린다.

```text
이 프로젝트에 runtime_memory_kit를 적용해줘.
preset과 agent stack은 repo 문맥에서 추론하고,
knowledge target은 명확한 shared wiki signal이 없으면 docs/knowledge로 잡아줘.
canonical CLI 순서대로 init -> bootstrap-assess -> discover full -> verify full까지 실행하고,
마지막에는 추론한 기본값, 생성된 파일, 남은 확인사항만 요약해줘.
```

## Done Criteria

- `runtime-memory.config.json`과 `docs/flows/runtime/*` 기본 뼈대가 준비됐다.
- `docs/knowledge/*` companion wiki가 생성되었거나, 명시된 external target에 같은 구조가 준비됐다.
- agent stack entry(`AGENTS.md`, `CLAUDE.md`, `docs/agent_overview.md` 등)가 선택된 stack 기준으로 준비됐다.
- `discover --mode full --write-inventory`와 `verify --mode full`이 실행됐다.
- 최종 보고에는 아래가 포함된다.
  - 추론한 preset / agent stack / knowledge target
  - 생성 또는 갱신된 파일
  - low-confidence question 또는 후속 확인사항

## 핵심 원칙

- 엔진은 공용 레포에 둔다.
- 프로젝트별 차이는 `runtime-memory.config.json`과 registry JSON에만 둔다.
- Supabase, Codex hook, Obsidian은 core가 아니라 adapter 또는 integration layer로 본다.
- deploy wrapper, operation journal, external dev memory도 core가 아니라 integration layer로 본다.
- runtime hard gate 위에 important change closeout을 optional lifecycle layer로 얹을 수 있게 한다.

## 빠른 시작

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

rmem init --list-presets
rmem init --target /path/to/project --preset generic-service --with-knowledge-wiki --with-raw-sources
rmem bootstrap-assess --repo-root /path/to/project --target /path/to/project/docs/knowledge
rmem source-init --target /path/to/project/raw
rmem agent-init --list-stacks
rmem agent-init --target /path/to/project --stack codex-first
rmem knowledge-verify --target /path/to/project/docs/knowledge
rmem knowledge-lint --target /path/to/project/docs/knowledge
rmem knowledge-search --target /path/to/project/docs/knowledge --query "primary flow"
rmem closeout open --target /path/to/project/docs/knowledge --repo-root /path/to/project --title "Cache restore fix" --paths web/src/app/page.tsx api/main.py
cd /path/to/project
rmem discover --mode full --write-inventory
rmem scaffold --feature-id purchase_checkout --register
rmem verify --mode full
```

## 생성되는 기본 파일

- `runtime-memory.config.json`
- `docs/flows/flow_overview.md`
- `docs/flows/runtime/index.md`
- `docs/flows/runtime/current_runtime.md`
- `docs/flows/runtime/schema.md`
- `docs/flows/runtime/log.md`
- `docs/flows/runtime/discovery_playbook.md`
- `docs/flows/runtime/verification_playbook.md`
- `docs/flows/runtime/feature_registry.json`
- `docs/flows/runtime/update_map.json`
- `docs/flows/runtime/verification_registry.json`
- `docs/flows/runtime/surface_inventory.json`
- `docs/flows/runtime/discovery_inventory.json`

선택적으로 `rmem init --with-knowledge-wiki` 또는 `rmem knowledge-init --target ...`를 쓰면 아래 companion wiki 파일도 만들 수 있다.

repo-local `docs/knowledge` 대신 외부 shared vault / 별도 wiki root를 쓰고 싶다면
`RUNTIME_MEMORY_PROJECT_WIKI_ROOT=/abs/path/to/project-wiki` 또는
`RUNTIME_MEMORY_PROJECT_WIKIS_ROOT=/abs/path/to/projects`를 설정하고,
필요하면 `runtime-memory.config.json` 에 `project_wiki.slug`를 둔다.
이후 companion knowledge / closeout 명령에는 `--target @auto`를 쓸 수 있다.

- `docs/knowledge/README.md`
- `docs/knowledge/index.md`
- `docs/knowledge/schema.md`
- `docs/knowledge/current_focus.md`
- `docs/knowledge/runtime_bridge.md`
- `docs/knowledge/log.md`
- `docs/knowledge/ingest_playbook.md`
- `docs/knowledge/lint_playbook.md`
- `docs/knowledge/product/README.md`
- `docs/knowledge/algorithms/README.md`
- `docs/knowledge/areas/AREA_TEMPLATE.md`
- `docs/knowledge/areas/project_loop.md`
- `docs/knowledge/areas/production_surface.md`
- `docs/knowledge/areas/system_contract.md`
- `docs/knowledge/areas/agent_operating_model.md`
- `docs/knowledge/areas/legacy_deep_notes.md`
- `docs/knowledge/decisions/README.md`
- `docs/knowledge/decisions/DECISION_TEMPLATE.md`
- `docs/knowledge/decisions/repo_runtime_vs_shared_knowledge.md`
- `docs/knowledge/decisions/primary_flow_before_lab.md`
- `docs/knowledge/decisions/single_canon_with_thin_bridges.md`
- `docs/knowledge/experiments/README.md`
- `docs/knowledge/experiments/EXPERIMENT_TEMPLATE.md`
- `docs/knowledge/experiments/knowledge_wiki_bootstrap.md`
- `docs/knowledge/experiments/agent_stack_bootstrap.md`

선택적으로 `rmem init --with-raw-sources` 또는 `rmem source-init --target ...`를 쓰면 아래 raw source library도 만들 수 있다.

- `raw/README.md`
- `raw/inbox/README.md`
- `raw/sources/README.md`
- `raw/sources/SOURCE_TEMPLATE.md`
- `raw/assets/README.md`

`rmem bootstrap-assess`를 추가로 실행하면 아래를 생성하거나 갱신한다.

- `docs/knowledge/bootstrap_assessment.md`
- default 상태인 `current_focus.md`, `areas/project_loop.md`, `areas/production_surface.md`, `areas/agent_operating_model.md`
- default 상태인 `decisions/primary_flow_before_lab.md`, `decisions/single_canon_with_thin_bridges.md`
- `log.md`의 bootstrap assessment entry

starter durable note에는 기본 metadata가 같이 들어간다.

- `status`
- `last_confirmed_at`
- `sources`
- 필요할 때 `superseded_by`

선택적으로 `rmem init --with-agent-stack` 또는 `rmem agent-init --target ...`를 쓰면 built-in agent memory starter도 만들 수 있다.

- `claude-first`
  - `CLAUDE.md`
  - `AGENTS.md`
  - `docs/agent_overview.md`
  - `.claude/skills/runtime-memory.md`
  - `.claude/skills/knowledge-memory.md`
  - `.cursor/rules/runtime-memory.mdc`
- `codex-first`
  - `AGENTS.md`
  - `CLAUDE.md`
  - `docs/agent_overview.md`
  - `.agents/skills/runtime-memory/SKILL.md`
  - `.agents/skills/knowledge-memory/SKILL.md`
  - `.codex/config.toml`
  - `.codex/rules/project.rules`
  - `.cursor/rules/runtime-memory.mdc`

## CLI

### `rmem init`

프로젝트에 runtime memory 기본 뼈대를 만든다.

```bash
rmem init --list-presets
rmem init --target . --preset react-supabase
rmem init --target . --preset generic-service
rmem init --target . --preset generic-service --with-knowledge-wiki --with-raw-sources --with-agent-stack
rmem init --target . --preset generic-service --with-knowledge-wiki --with-raw-sources --with-agent-stack --agent-stack codex-first
```

`generic-service` preset은 mixed service / polyglot repo에서 시작점으로 쓰는 broad bootstrap이다.
실제로 운영할 때는 scan root를 프로젝트에 맞게 좁혀서 쓰는 것을 권장한다.

`--with-knowledge-wiki`는 repo 안 `docs/knowledge/*`에 companion wiki skeleton도 같이 만든다.
repo 밖 Obsidian vault나 별도 knowledge repo에 둘 거면 `rmem knowledge-init --target /path/to/wiki-root`를 따로 호출하면 된다.
unknown repo면 knowledge wiki를 만든 직후 `rmem bootstrap-assess --repo-root <project-root> --target <wiki-root>`를 실행해
proposed knowledge root, top-level canon, agent stack, primary flow를 먼저 초안화하는 것을 권장한다.

`--with-raw-sources`는 repo 안 `raw/*` immutable source library scaffold도 같이 만든다.
raw layer를 repo 밖에 두고 싶으면 `rmem source-init --target /path/to/source-root`를 별도로 호출하면 된다.

`--with-agent-stack`은 built-in memory starter를 같이 만든다.
기본값은 `claude-first`이고, `--agent-stack codex-first`를 주면 `AGENTS.md` canon 기반 starter를 만든다.
이미 풍부한 agent 레이어가 있는 프로젝트라면 보통은 `agent-init` 결과를 그대로 덮어쓰기보다 memory section만 merge 하는 편이 낫다.

### `rmem knowledge-lint`

companion knowledge wiki가 `current_focus.md` giant note로 무너지지 않았는지 점검한다.

```bash
rmem knowledge-lint --target docs/knowledge
rmem knowledge-lint --target ~/vaults/my-project-wiki
rmem knowledge-lint --target docs/knowledge --stale-days 60
rmem knowledge-lint --target docs/knowledge --legacy-root docs/history_archive
```

- `current_focus.md` 줄 수가 과도한지 본다.
- durable `areas/*`, `decisions/*`, `experiments/*` 승격이 안 된 상태를 경고한다.
- durable note의 `status`, `last_confirmed_at`, `sources`, `superseded_by` metadata를 점검한다.
- orphan note, superseded note 참조, stale active note, 오래 방치된 raw inbox note를 같이 본다.
- repo config를 읽을 수 있으면 `runtime-memory.config.json` 의 `knowledge.legacy_roots`를 같이 검사한다.
- configured legacy archive note는 `Legacy archive`, `Read first`, `Current canon link`, `Do not append here` header가 없으면 fail한다.
- `Current canon link`는 현재 knowledge root 안 canon note를 실제로 가리켜야 한다.
- `README`, template, operations log, generated note는 legacy archive lint 대상에서 기본 제외된다.
- 필요하면 `--config`, `--repo-root`, `--legacy-root`로 config source와 검사 범위를 명시적으로 덮어쓸 수 있다.
- runtime gate와 달리 hard same-changeset blocker가 아니라 운영 lint로 쓴다.

### `rmem knowledge-search`

knowledge wiki를 로컬 markdown 기준으로 가볍게 검색한다.

```bash
rmem knowledge-search --target docs/knowledge --query "primary flow"
rmem knowledge-search --target docs/knowledge --query "review verdict" --kind decision --status active
rmem knowledge-search --target docs/knowledge --query "market brief" --include-raw
```

- graph DB나 embedding 인프라를 기본 전제로 하지 않는다.
- title, heading, body hit와 `status`, `current_focus`, `index` reference를 함께 점수화한다.
- `--include-raw`를 주면 `raw/sources/*`도 같이 검색한다.

### `rmem bootstrap-assess`

unknown repo onboarding에서 knowledge root / canon / primary flow의 첫 초안을 만든다.

```bash
rmem bootstrap-assess --repo-root . --target @auto
rmem bootstrap-assess --repo-root . --target docs/knowledge
rmem bootstrap-assess --repo-root . --target ~/vaults/my-project-wiki
rmem bootstrap-assess --repo-root . --target docs/knowledge --no-seed
```

- `bootstrap_assessment.md`를 항상 갱신한다.
- knowledge root가 repo-local인지 external shared wiki root인지 제안한다.
- top-level canon (`CLAUDE.md` or `AGENTS.md`)과 starter stack (`claude-first` or `codex-first`)을 제안한다.
- primary flow 후보와 secondary/admin/debug 후보를 뽑는다.
- target note가 아직 default starter 상태면 `current_focus.md`, 주요 `areas/*`, 주요 `decisions/*`를 assessment 결과로 seed 한다.
- low-confidence proposal이나 남은 질문은 `questions_for_user_if_needed`로 남긴다.

### `rmem knowledge-verify`

companion knowledge wiki가 starter hub와 starter durable page를 갖춘 operating model인지 검증한다.

```bash
rmem knowledge-verify --repo-root . --target @auto
rmem knowledge-verify --target docs/knowledge
rmem knowledge-verify --target ~/vaults/my-project-wiki
```

- hub (`product/*`, `algorithms/*`, `decisions/*`, `experiments/*`)가 있는지 본다.
- starter `areas/*`, `decisions/*`, `experiments/*`가 있는지 본다.
- giant `current_focus` drift 검사는 `knowledge-lint`가 맡고, 구조 검사는 `knowledge-verify`가 맡는다.

### `rmem knowledge-init`

runtime gate와 별개인 companion knowledge wiki의 기본 뼈대를 만든다.

```bash
rmem knowledge-init --repo-root . --target @auto
rmem knowledge-init --target docs/knowledge
rmem knowledge-init --target ~/vaults/my-project-wiki
rmem bootstrap-assess --repo-root . --target docs/knowledge
rmem bootstrap-assess --repo-root . --target ~/vaults/my-project-wiki
```

이 companion wiki는 product, algorithm, experiment, user intent 같은 누적형 지식을 담는 층이다.
`rmem gate`는 이 레이어를 same-changeset 차단 대상으로 보지 않는다.
starter durable note에는 기본 metadata가 자동으로 심어진다.
이미 사람이 많이 수정한 wiki에 빠진 metadata만 메우고 싶다면 `rmem knowledge-sync-metadata --target @auto --repo-root .`를 쓴다.

### `rmem knowledge-path`

repo-local `docs/knowledge`와 external shared wiki root 중 어디를 써야 하는지 path로 풀어준다.

```bash
rmem knowledge-path --repo-root .
rmem knowledge-path --repo-root . --mode external --format path
rmem knowledge-path --repo-root . --config /path/to/runtime-memory.config.json
```

- `mode=auto`면 external shared wiki root env가 있으면 그쪽을, 없으면 repo-local `docs/knowledge`를 반환한다.
- `mode=external`은 `RUNTIME_MEMORY_PROJECT_WIKI_ROOT` 또는 `RUNTIME_MEMORY_PROJECT_WIKIS_ROOT`가 없으면 fail한다.
- folder name은 `RUNTIME_MEMORY_PROJECT_WIKI_SLUG`, `runtime-memory.config.json` 의 `project_wiki.slug`, git remote repo명, local folder명 순으로 정한다.
- 기존 local bridge와의 호환을 위해 `OBSIDIAN_PROJECT_WIKI_ROOT`, `OBSIDIAN_PROJECT_WIKIS_ROOT`, `OBSIDIAN_PROJECT_WIKI_SLUG`도 같이 읽는다.

### `rmem knowledge-sync-metadata`

durable knowledge note에 `kind`, `status`, `last_confirmed_at`, `sources`가 빠졌을 때 최소 metadata를 보강한다.

```bash
rmem knowledge-sync-metadata --repo-root . --target @auto
rmem knowledge-sync-metadata --target docs/knowledge
rmem knowledge-sync-metadata --repo-root . --target @auto --force
```

- starter seed 직후가 아니라 사람이 직접 wiki를 오래 굴린 뒤 metadata가 드문드문 빠졌을 때 유용하다.
- `sources`가 비어 있으면 outbound link와 본문 reference를 기반으로 추론하고, 그래도 없으면 kind별 fallback을 쓴다.
- `force`를 주면 기존 metadata가 있어도 다시 계산한다.

### `rmem source-init`

repo 안 또는 별도 경로에 immutable raw source library의 기본 뼈대를 만든다.

```bash
rmem source-init --target raw
rmem source-init --target ~/vaults/my-project-sources
```

- `inbox/`는 새로 들어온 input staging lane이다.
- `sources/`는 curated source record의 canonical lane이다.
- `assets/`는 PDF, CSV, 이미지, transcript export 같은 attachment lane이다.
- source에서 나온 synthesis는 raw layer가 아니라 companion knowledge wiki와 runtime docs로 승격한다.

### `rmem agent-init`

built-in agent memory starter를 프로젝트에 만든다.

```bash
rmem agent-init --target .
rmem agent-init --target . --stack claude-first
rmem agent-init --target . --stack codex-first
rmem agent-init --list-stacks
```

- stack별로 `CLAUDE.md` canon 또는 `AGENTS.md` canon에 맞는 starter를 만든다.
- `claude-first`는 `.claude/skills/*`, `codex-first`는 `.agents/skills/*`와 `.codex/*`를 같이 만든다.
- full project constitution을 대신하는 것이 아니라 runtime/knowledge memory starter를 빠르게 붙이는 용도다.
- 이미 정본 agent 레이어가 있는 프로젝트면 필요한 section만 merge 하는 편이 안전하다.

### `rmem discover`

설정된 scan root와 inventory를 읽어 feature coverage를 계산한다.

```bash
rmem discover --mode full --write-inventory
rmem discover --mode targeted --paths src/pages/Checkout.tsx supabase/functions/create-checkout-session/
```

### `rmem verify`

runtime 문서 구조, registry 연결, stale 검증일을 확인한다.

```bash
rmem verify --mode minimal --paths docs/flows/runtime/current_runtime.md
rmem verify --mode full
```

### `rmem scaffold`

feature registry의 scaffold 항목을 바탕으로 flow/entity 초안을 생성한다.

```bash
rmem scaffold --feature-id purchase_checkout --register
```

### `rmem gate`

변경 path 집합을 기준으로 targeted discovery, `update_map.json` 매핑, minimal verifier를 한 번에 실행한다.

```bash
rmem gate --paths \
  src/pages/Checkout.tsx \
  docs/flows/flow_overview.md \
  docs/flows/runtime/current_runtime.md \
  docs/flows/runtime/verification_registry.json \
  docs/flows/runtime/flows/purchase_checkout.md \
  docs/flows/runtime/entities/functions/create-checkout-session.md
```

이 명령은 아래를 순서대로 본다.

- 변경 path 중 runtime candidate를 추린다.
- candidate path가 `feature_registry.json`에 등록돼 있는지 targeted discovery로 확인한다.
- candidate path가 매칭하는 `update_map.json` rule을 찾는다.
- 같은 변경셋에 필요한 runtime 문서와 episode 문서가 포함됐는지 검사한다.
- 필요한 문서가 모두 있으면 `rmem verify --mode minimal`을 같은 문서 집합에 대해 실행한다.

### `rmem closeout`

important runtime/product/algorithm change를 chat history나 unstaged diff에만 두지 않고,
companion knowledge wiki의 `experiments/*` note로 남긴다.

```bash
rmem closeout open \
  --target @auto \
  --repo-root . \
  --title "Cache restore fix" \
  --paths web/src/app/page.tsx api/main.py

rmem closeout check \
  --target @auto \
  --repo-root . \
  --paths web/src/app/page.tsx api/main.py \
  --require-delivery-status implemented_local

rmem closeout mark \
  --target @auto \
  --repo-root . \
  --paths web/src/app/page.tsx api/main.py \
  --delivery-status committed \
  --commit HEAD
```

이 명령은 세 가지를 나눈다.

- `open`
  - 중요한 문제 인지 / change slice를 experiment closeout note로 만든다.
- `check`
  - commit / push / deploy / migration wrapper나 hook에서 "기록이 있는지"를 검사한다.
- `mark`
  - 같은 note 안에서 `delivery_status`, `deployment_status`, `migration_status`를 전이시킨다.
  - `--paths`를 쓰면 generic wrapper가 note path를 몰라도 matching closeout note를 자동 갱신할 수 있다.

권장 lifecycle wrapper 패턴은 아래와 같다.

- commit wrapper
  - pre: `rmem gate --paths <changed-paths...>`
  - pre: `rmem closeout check --target @auto --repo-root . --paths <changed-paths...> --require-delivery-status implemented_local`
  - post-success: `rmem closeout mark --target @auto --repo-root . --paths <changed-paths...> --delivery-status committed --commit HEAD`
- push wrapper
  - pre: `rmem closeout check --target @auto --repo-root . --paths <changed-paths...> --require-delivery-status committed`
  - post-success: `rmem closeout mark --target @auto --repo-root . --paths <changed-paths...> --delivery-status pushed --push-ref origin/main`
- deploy wrapper
  - pre: `rmem closeout check --target @auto --repo-root . --paths <changed-paths...> --require-delivery-status implemented_local`
  - post-success: `rmem closeout mark --target @auto --repo-root . --paths <changed-paths...> --deployment-status deployed --deployment <deployment-id>`
- migration wrapper
  - pre: `rmem closeout check --target @auto --repo-root . --paths <changed-paths...> --require-delivery-status implemented_local`
  - post-success: `rmem closeout mark --target @auto --repo-root . --paths <changed-paths...> --migration-status applied --migration <migration-id>`

운영상 주의할 점도 있다.

- `open`은 보통 local implementation 시점에 note를 만들고 `delivery_status=implemented_local`로 시작한다.
- `mark`는 성공한 commit / push / deploy / migration 직후 같은 note를 다시 수정하므로, wrapper 실행 뒤 working tree에 closeout note가 modified 상태로 남을 수 있다.
- 즉 lifecycle metadata까지 repo history에 남기고 싶으면 그 후속 docs-sync commit 정책을 프로젝트 쪽에서 따로 정해야 한다. `runtime-memory-kit` core는 status 기록 명령만 제공하고, 그 후속 commit/push 정책은 integration layer가 맡는다.

## 파일 역할

- `runtime-memory.config.json`
  - 경로, scan root, ignore rule, verify section rule 같은 프로젝트 레벨 설정
  - optional `project_wiki.slug`를 두면 external shared wiki root folder name 해석에 쓴다.
- `feature_registry.json`
  - runtime surface를 어떤 feature가 커버하는지 정의
- `update_map.json`
  - 특정 변경이 어떤 runtime 문서를 같이 요구하는지 정의
- `verification_registry.json`
  - 각 문서의 kind, 검증일, verification source를 정의
- `surface_inventory.json`
  - curated input inventory. live include surface와 parked surface를 나눠 담는다.
- `discovery_inventory.json`
  - `rmem discover --write-inventory`의 generated output. coverage 결과와 uncovered surface를 기록한다.
- `gate`
  - editor / agent hook이 호출할 공용 runtime sync gate. path별 mandatory doc 계산은 `update_map.json`이 맡는다.
- `closeout`
  - important change/finding을 experiment note로 남기고 local / commit / push / deploy / migration 상태를 구분하는 optional lifecycle layer
- companion knowledge wiki
  - product/algorithm/experiment/decision 같은 compounding knowledge를 위한 optional layer. runtime gate와는 별개로 운용한다.
- agent memory starter
  - claude-first / codex-first 프로젝트가 runtime/knowledge read-order를 빠르게 붙일 수 있게 하는 optional bootstrap layer
- bootstrap assessment
  - unknown repo에서 proposed knowledge root / canon / primary flow를 먼저 고정하는 onboarding layer
- raw source library
  - immutable input, attachment, provenance staging을 위한 optional bootstrap layer
- knowledge metadata
  - durable note의 status / last_confirmed_at / sources / superseded_by discipline
- knowledge search
  - file-first local query layer. graph DB 없이 note title/body/status/current_focus/index를 같이 검색한다.

## 현재 포함 범위

- config-driven filesystem scanning
- config-driven inventory scanning
- feature discovery coverage audit
- runtime doc structure verification
- flow/entity scaffold generation
- shared runtime doc sync gate (`rmem gate`)
- important change closeout + lifecycle tracking (`rmem closeout`)
- knowledge note metadata + staleness/orphan lint
- lightweight knowledge search (`rmem knowledge-search`)
- React + Supabase용 기본 preset
- mixed service용 generic-service preset

## 검증된 흐름

현재 레포에는 `examples/minimal-react-supabase/`, `examples/minimal-service-runtime/` 예제가 포함되어 있고, 아래 흐름을 실제로 통과했다.

```bash
rmem scaffold --repo-root examples/minimal-react-supabase --feature-id purchase_checkout --register
rmem scaffold --repo-root examples/minimal-react-supabase --feature-id payment_webhook --register
rmem scaffold --repo-root examples/minimal-react-supabase --feature-id auth_entry --register
rmem scaffold --repo-root examples/minimal-react-supabase --feature-id admin_dashboard_shell --register
rmem discover --repo-root examples/minimal-react-supabase --mode full --write-inventory
rmem verify --repo-root examples/minimal-react-supabase --mode full
rmem gate --repo-root examples/minimal-react-supabase --paths \
  src/pages/Checkout.tsx \
  docs/flows/flow_overview.md \
  docs/flows/runtime/current_runtime.md \
  docs/flows/runtime/verification_registry.json \
  docs/flows/runtime/flows/purchase_checkout.md \
  docs/flows/runtime/entities/functions/create-checkout-session.md

rmem discover --repo-root examples/minimal-service-runtime --mode full --write-inventory
rmem verify --repo-root examples/minimal-service-runtime --mode full
rmem knowledge-verify --target examples/minimal-service-runtime/docs/knowledge
rmem knowledge-lint --target examples/minimal-service-runtime/docs/knowledge
```

## Custom Service Bootstrap

Next.js + FastAPI + worker 같은 mixed service에서는 아래 흐름을 권장한다.

1. `rmem init --target /path/to/project --preset generic-service`
2. product/algorithm reasoning과 source provenance가 중요하면 `--with-knowledge-wiki --with-raw-sources`를 붙인다.
3. claude-first 또는 codex-first stack이 필요하면 `--with-agent-stack --agent-stack <stack>` 또는 `rmem agent-init --stack <stack>`을 붙인다.
4. broad scan root를 프로젝트의 실제 진입점 위주로 좁힌다.
5. 코드 파일 외 runtime surface는 `surface_inventory.json`에 추가한다.
6. `feature_registry.json`과 `update_map.json`으로 문서 요구사항을 고정한다.
7. deploy wrapper, Obsidian, operation memory 같은 것은 project integration layer에서 처리한다.

`examples/minimal-service-runtime/`는 위 패턴의 최소 예제다.

## Companion Knowledge Wiki

runtime memory만으로는 "서비스가 지금 어떻게 굴러가나"는 잡히지만,
"왜 이렇게 바꾸고 있는가", "무슨 제품 가설이 살아 있나", "어떤 실험에서 무엇을 배웠나"까지는 충분히 누적되지 않는 경우가 많다.

그럴 때는 runtime docs와 별개로 companion knowledge wiki를 두는 것이 좋다.

- runtime docs
  - current topology, flow, entity, side effect의 executable truth
- companion knowledge wiki
  - product, algorithm, experiment, user intent, decision의 living synthesis
- raw sources
  - 기사, spec, meeting note, research memo 같은 immutable input

repo 안에 raw layer를 두고 싶으면 `rmem init --with-raw-sources` 또는 `rmem source-init --target raw`를 쓴다.
이 레이어는 `raw/inbox`, `raw/sources`, `raw/assets`로 나뉘고,
knowledge wiki와 runtime docs가 어디서 왔는지 provenance를 남기는 입력층으로 쓴다.

이 구조는 Karpathy가 제안한 LLM wiki 패턴처럼 raw source와 living wiki를 분리하는 쪽에 가깝다.
동시에 Graphiti가 강조하는 provenance / evolving truth 관점도 가져와,
current truth와 historical trail을 다른 file lane에 남기려 한다.
companion wiki는 매 쿼리마다 raw source를 다시 조합하는 대신, 이미 정리된 durable synthesis를 다음 세션이 바로 읽게 만드는 용도다.

중요한 점은 역할 분리다.

- runtime truth를 knowledge wiki에 복사하지 않는다.
- product/algorithm reasoning을 runtime docs에 tuning diary처럼 누적하지 않는다.
- same-changeset gate는 runtime docs에만 적용하고, companion wiki는 ingest/query/lint cadence로 관리한다.
- 다만 중요한 change/finding은 `experiments/*` closeout note로 남기고, commit/push/deploy/migration 여부를 같은 note metadata로 이어서 추적하는 편이 좋다.
- `current_focus.md`는 짧은 dashboard로 유지하고, reasoning은 `areas/*`, `decisions/*`, `experiments/*`로 승격한다.
- durable `areas/*`, `decisions/*`, `experiments/*` note에는 `status`, `last_confirmed_at`, `sources` 같은 lightweight metadata를 두고, 필요하면 closeout delivery metadata를 덧붙인다.
- bootstrap 시 hub `product/*`, `algorithms/*`, starter `areas/*`, `decisions/*`, `experiments/*`를 같이 두고, 그 page를 첫 promotion target으로 쓴다.
- mixed-agent 환경에서는 `single canon + thin bridges`를 기본값으로 두고, runtime required doc 계산은 `rmem gate`로 공용화한다.

여러 팀원이 각자 다른 clone/branch에서 작업할 수 있다면 branch-local current runtime truth는 하나가 아니다.
그 경우 companion wiki는 shared knowledge lane으로 두고, 현재 실행 truth는 각 clone의 runtime docs에 남기는 쪽이 안전하다.
clone 없이 합의된 기준 상태를 보여줘야 하면 `main` 같은 기준 브랜치에서 published snapshot note를 별도로 두면 된다.

cross-project visibility가 중요하면 shared vault 안에 **실제 markdown 파일**이 있어야 한다.
로컬 repo 절대경로를 가리키는 bridge note만으로는 다른 팀원이 상세 문서를 바로 읽을 수 없다.
이 경우 `rmem knowledge-init --target <shared-vault/project-wiki>`로 shared wiki root를 durable knowledge root로 두는 쪽이 더 자연스럽다.
단, branch-local current runtime truth는 여전히 각 clone의 repo runtime docs가 맡는다.
repo에도 같은 내용을 두고 싶다면 one-way full mirror나 fallback copy로 취급하고, 두 위치를 동시에 canonical로 운영하지 않는 편이 안전하다.

## Companion Integrations

이 레포는 runtime memory와 runtime sync gate를 담당하고, 선택적으로 companion knowledge wiki와 built-in agent memory starter도 제공한다.
Claude 정본 프로젝트를 Codex에 붙이는 얇은 브리지는 companion repo `rathmango/claude-codex-bridge-kit`가 맡는 쪽을 권장한다.

- bridge kit: `CLAUDE.md`, `.claude/skills/*`, `AGENTS.md`, `.codex/`의 얇은 연결
- runtime-memory-kit: `flow_overview`, `runtime/*`, `feature_registry`, `update_map`, `verification_registry`, `rmem gate`, optional `rmem closeout`
- companion knowledge wiki: `docs/knowledge/*` 또는 외부 wiki root의 schema/index/current_focus/log/templates
- agent memory starter: optional `claude-first` / `codex-first` starter for top-level canon, skills, and reminder rules

추천 조합은 아래와 같다.

1. Claude 정본 프로젝트면 먼저 bridge kit로 `AGENTS.md`, `.agents/skills`, `.codex/` 최소 브리지를 붙인다.
2. repo에 아무 agent layer가 없다면 `rmem agent-init --target . --stack <claude-first|codex-first>`로 memory starter를 먼저 붙여도 된다.
3. 그 다음 이 레포의 `rmem gate`를 Codex / Claude Code / Cursor의 hook, wrapper script, pre-push gate에서 호출한다.
4. 중요한 change/finding 기록까지 강제하고 싶으면 `rmem closeout check`와 `rmem closeout mark`를 commit/push/deploy/migration wrapper에 붙인다.
5. product/algorithm/experiment 기억이 중요하면 `rmem init --with-knowledge-wiki` 또는 `rmem knowledge-init`으로 companion wiki도 붙인다.
6. source provenance가 중요하면 `rmem init --with-raw-sources` 또는 `rmem source-init`으로 raw source library도 붙인다.
7. 주기적으로 `rmem knowledge-verify --target <wiki-root>`, `rmem knowledge-lint --target <wiki-root>`로 knowledge wiki 상태를 점검한다.
8. 필요하면 `rmem knowledge-search --target <wiki-root> --query "<topic>"`로 living canon과 raw source를 탐색한다.
9. `rmem discover --mode full --write-inventory`, `rmem verify --mode full`로 runtime audit를 돈다.

환경별 가이드는 아래 문서를 본다.

- `docs/integrations/agent-stack-topologies.md`
- `docs/integrations/origins-and-deviations.md`
- `docs/integrations/codex-first-agent-stack.md`
- `docs/integrations/unknown-repo-onboarding.md`
- `hooks/codex/README.md`
- `hooks/claude-code/README.md`
- `hooks/cursor/README.md`
- `docs/integrations/claude-first-agent-stack.md`
- `docs/integrations/companion-knowledge-wiki.md`

## 다음 확장 포인트

- Supabase MCP inventory sync adapter
- GitHub Actions 예제
- registry schema validation 강화
