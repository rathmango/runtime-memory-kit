# Companion Knowledge Wiki

`runtime-memory-kit`의 core는 여전히 runtime docs와 runtime sync gate다.
하지만 실제 프로젝트를 오래 운영하다 보면 runtime truth만으로는 부족한 경우가 많다.

- 제품이 왜 이 방향으로 가고 있는지
- 어떤 알고리즘/시장 가설이 살아 있는지
- 최근 실험에서 무엇을 배웠는지
- 다음 세션의 LLM이 어떤 open question부터 이어받아야 하는지

이런 내용은 code-adjacent runtime docs에 그대로 섞기보다 별도의 companion knowledge wiki로 두는 편이 낫다.

## Design Lineage

이 문서가 설명하는 companion wiki 구조는 두 축에서 왔다.

- Graphiti
  - memory를 temporal context와 provenance 문제로 본다.
- LLM Wiki
  - raw sources / wiki / schema와 ingest / query / lint 운영 모델을 제안한다.

`runtime-memory-kit`는 여기서 한 걸음 더 나가 software repo에 맞게
`runtime docs`를 별도 레이어로 추가한다.

- raw sources
- runtime docs
- companion knowledge wiki
- agent schema / starter

이유는 단순하다.
software repo에서는 branch-local executable truth와 durable reasoning을 분리하지 않으면
shared wiki가 current runtime mirror처럼 오염되기 쉽기 때문이다.

## 어떤 구조가 좋은가

권장하는 기본 split은 아래 세 층이다.

1. raw sources
2. runtime docs
3. companion knowledge wiki

각 역할은 다르다.

- raw sources
  - 기사, spec, call note, transcript, 리서치 메모 같은 immutable input
- runtime docs
  - 현재 서비스 path, flow, entity, side effect의 executable truth
- companion knowledge wiki
  - product, algorithm, experiment, decision, user intent의 living synthesis

중요한 runtime/product/algorithm change를 "이번 세션에 뭘 알아냈고 뭘 바꿨는지"까지 남기고 싶다면,
companion wiki의 `experiments/*` note를 closeout record로 쓰는 것이 자연스럽다.
이때 `rmem closeout open/check/mark`를 같이 쓰면
local implementation과 commit / push / deploy / migration lifecycle을 같은 note에 이어서 적을 수 있다.

핵심은 "둘 다 쓰는 것"이 아니라 "같은 사실을 두 군데서 정본처럼 중복 관리하지 않는 것"이다.

## 언제 이 구조가 맞는가

아래 중 두세 개 이상에 해당하면 companion wiki가 도움이 된다.

- 같은 제품/알고리즘 논의를 세션마다 다시 설명하게 된다.
- runtime docs는 있는데 왜 그런 결정을 했는지가 누적되지 않는다.
- 실험 로그가 chat history에만 남고 durable page로 승격되지 않는다.
- product intent와 runtime truth를 같은 문서에 섞으니 둘 다 읽기 어려워진다.

## cross-project visibility가 중요할 때

team shared vault에서 다른 프로젝트의 현재 thinking을 바로 읽고 싶다면,
shared vault 안에 **실제 markdown 파일**이 있어야 한다.

아래는 보이지만:

- shared Obsidian 안에 실제로 존재하는 note
- shared vault 안에 project knowledge root로 저장된 page
- shared vault로 full mirror된 wiki page

아래는 자동으로 안 보인다.

- 팀원의 로컬 repo 절대경로를 가리키는 bridge note의 target file
- 팀원 로컬 머신에만 존재하는 markdown

즉 shared visibility가 필요하면 "로컬 path를 가리키는 구조"보다
"shared vault 안에 shared knowledge wiki가 실제 파일로 존재하는 구조"가 맞다.
repo에도 같은 내용을 두고 싶다면 one-way full mirror로 보고, 양쪽을 동시에 편집하는 이중 정본 구조는 피하는 편이 낫다.

다만 shared wiki를 current runtime single source처럼 쓰면 안 된다.
팀원이 각자 다른 clone/branch를 들고 있으면 branch-local current runtime truth가 동시에 여러 개일 수 있기 때문이다.
그 경우 현재 실행 behavior는 각 clone의 repo runtime docs가 맡고, shared wiki는 durable knowledge lane으로 제한하는 쪽이 맞다.
clone 없이 합의된 기준 상태를 보여줘야 하면 `main` 같은 기준 브랜치에서 published snapshot note를 별도로 두면 된다.

## 무엇을 어디에 두나

runtime docs에 둘 것:

- 현재 동작 경로
- flow/entity 설명
- side effect와 canonical path
- verification source

companion wiki에 둘 것:

- durable product understanding
- 알고리즘 reasoning과 실패 사례
- 실험 노트와 promoted rule
- user intent, decision, revisit signal
- important change/finding closeout과 release lifecycle trace

두 곳 모두에 두지 말 것:

- 동일한 topology 요약
- 동일한 결론의 중복 summary
- code path 설명을 복붙한 knowledge page

## bootstrap 방법

repo 안에 둘 경우:

```bash
rmem init --target . --preset generic-service --with-knowledge-wiki --with-raw-sources
rmem bootstrap-assess --repo-root . --target docs/knowledge
```

외부 Obsidian vault나 별도 wiki root에 둘 경우:

```bash
rmem knowledge-init --repo-root . --target ~/vaults/my-project-wiki
rmem source-init --target ~/vaults/my-project-sources
rmem bootstrap-assess --repo-root . --target ~/vaults/my-project-wiki
```

shared vault 아래에서 project folder name을 자동으로 풀고 싶다면:

```bash
export RUNTIME_MEMORY_PROJECT_WIKIS_ROOT=~/vaults/projects
rmem knowledge-path --repo-root . --mode auto
rmem knowledge-init --repo-root . --target @auto
rmem bootstrap-assess --repo-root . --target @auto
```

- folder slug는 `RUNTIME_MEMORY_PROJECT_WIKI_SLUG`, `runtime-memory.config.json` 의 `project_wiki.slug`, git remote repo명, local folder명 순으로 정한다.
- 특정 project wiki absolute root를 이미 알고 있으면 `RUNTIME_MEMORY_PROJECT_WIKI_ROOT=/abs/path/to/project-wiki`를 직접 써도 된다.
- 사람이 직접 오래 운영한 wiki에 빠진 metadata만 메우고 싶으면 `rmem knowledge-sync-metadata --repo-root . --target @auto`를 쓴다.

`rmem bootstrap-assess`는 아래를 한다.

- `bootstrap_assessment.md`를 생성하거나 갱신한다.
- proposed knowledge root, top-level canon, starter stack, primary flow를 초안으로 남긴다.
- starter page가 아직 default 상태면 `current_focus.md`, `areas/project_loop.md`, `areas/production_surface.md`, `areas/agent_operating_model.md`, `decisions/primary_flow_before_lab.md`, `decisions/single_canon_with_thin_bridges.md`를 그 초안으로 채운다.
- low-confidence proposal과 남은 질문을 `Questions For User If Needed`에 남긴다.

생성되는 기본 파일은 아래와 같다.

- `README.md`
- `index.md`
- `schema.md`
- `current_focus.md`
- `runtime_bridge.md`
- `log.md`
- `ingest_playbook.md`
- `lint_playbook.md`
- `product/README.md`
- `algorithms/README.md`
- `areas/AREA_TEMPLATE.md`
- `areas/project_loop.md`
- `areas/production_surface.md`
- `areas/system_contract.md`
- `areas/agent_operating_model.md`
- `areas/legacy_deep_notes.md`
- `decisions/README.md`
- `decisions/DECISION_TEMPLATE.md`
- `decisions/repo_runtime_vs_shared_knowledge.md`
- `decisions/primary_flow_before_lab.md`
- `decisions/single_canon_with_thin_bridges.md`
- `experiments/README.md`
- `experiments/EXPERIMENT_TEMPLATE.md`
- `experiments/knowledge_wiki_bootstrap.md`
- `experiments/agent_stack_bootstrap.md`

repo 안 source provenance도 같이 운영하려면 아래 raw source library를 같이 둔다.

- `raw/README.md`
- `raw/inbox/README.md`
- `raw/sources/README.md`
- `raw/sources/SOURCE_TEMPLATE.md`
- `raw/assets/README.md`

이후 assessment-generated 파일:

- `bootstrap_assessment.md`

starter durable note에는 기본 metadata가 같이 들어간다.

- `status`
- `last_confirmed_at`
- `sources`
- 필요 시 `superseded_by`

code-affecting experiment나 important closeout slice에는 optional delivery metadata를 더 붙일 수 있다.

- `delivery_status`
- `deployment_status`
- `migration_status`
- `delivery_updated_at`
- `change_paths`
- `commits`, `pushes`, `deployments`, `migrations`

## 운영 규칙

- runtime gate는 runtime docs만 검사한다.
- raw sources는 immutable input lane으로 두고, synthesis는 wiki와 runtime docs로 승격한다.
- companion wiki는 same-changeset hard gate보다 ingest/query/lint cadence로 운영한다.
- 다만 중요한 change/finding은 `experiments/*` closeout note로 남기고, commit/push/deploy/migration 여부를 같은 note metadata로 이어서 추적하는 편이 좋다.
- durable `areas/*`, `decisions/*`, `experiments/*` note에는 lightweight metadata를 둔다.
  - `status`
  - `last_confirmed_at`
  - `sources`
  - 필요 시 `superseded_by`
- `current_focus.md`는 짧은 dashboard로 유지한다. 길어지기 시작하면 `areas/*`, `decisions/*`, `experiments/*`로 승격한다.
- starter hub `product/*`, `algorithms/*`와 starter `areas/*`, `decisions/*`, `experiments/*`는 샘플이 아니라 첫 durable promotion target으로 유지한다.
- unknown repo에서는 `rmem bootstrap-assess`를 먼저 돌리고, low-confidence question은 durable note를 키우기 전에 사용자에게 확인한다.
- mixed-agent 환경에서는 `single canon + thin bridges`를 기본값으로 두고, runtime required doc 계산은 `rmem gate`에 모은다.
- 큰 실험이나 중요한 판단 변경이 있으면 `areas/*`, `decisions/*`, `experiments/*`를 갱신하고 `log.md`에 남긴다.
- 중요한 change/finding을 release lifecycle까지 추적하고 싶으면 `rmem closeout open/check/mark`를 commit/push/deploy/migration wrapper와 같이 쓴다.
- generic wrapper는 note path를 모르기 쉽기 때문에 post-success 갱신은 `rmem closeout mark --paths <changed-paths...>`를 기준으로 두는 편이 좋다.
- post-success `mark`는 closeout note를 다시 쓰므로, working tree에 그 note가 modified 상태로 남을 수 있다. 이 후속 docs-sync commit/push 정책은 project integration layer가 맡는다.
- runtime behavior가 바뀌었다면 companion wiki만 고치지 말고 runtime docs도 함께 갱신한다.
- 필요하면 `rmem knowledge-verify --target <wiki-root>`로 기본 구조와 starter page 존재 여부를 먼저 확인한다.
- 필요하면 `rmem knowledge-lint --target <wiki-root>`로 giant current_focus / missing promotion 상태를 점검한다.
- 필요하면 `rmem knowledge-search --target <wiki-root> --query "<topic>"`로 living canon을 가볍게 찾는다.

## 추천 읽기 순서

1. `current_focus.md`
2. `runtime_bridge.md`
3. `index.md`
4. 관련 hub (`product/*`, `algorithms/*`, `decisions/*`, `experiments/*`)
5. 관련 `areas/*`
6. 살아 있는 `decisions/*`
7. 최신 `experiments/*`

## anti-pattern

- runtime docs를 external wiki로 복사해두고 repo docs도 따로 유지하는 것
- shared wiki를 branch-local current runtime mirror처럼 취급하는 것
- 실험 결과를 `experiments/*`에만 남기고 durable page로 승격하지 않는 것
- decision page를 만들었는데 revisit signal 없이 영구 truth처럼 굳히는 것

보다 자세한 lineage와 deliberate deviation 설명은 `docs/integrations/origins-and-deviations.md`를 본다.
