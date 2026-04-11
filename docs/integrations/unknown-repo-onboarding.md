# Unknown Repo Onboarding

이 문서는 `runtime-memory-kit`를 처음 보는 프로젝트에 붙일 때
runtime docs, companion knowledge wiki, agent stack을 어떤 순서로 정리해야 하는지 설명한다.

목표는 두 가지다.

- 첫날부터 giant scratchpad로 무너지지 않는 구조를 세운다.
- 프로젝트 고유의 runtime truth와 durable knowledge를 어디에 둘지 빨리 고정한다.

## 0. Bootstrap Assessment First

unknown repo에서는 사람이 처음부터 다 정하기보다 먼저 broad bootstrap을 한 뒤 assessment를 돌리는 편이 빠르다.

repo-local knowledge root를 쓸 경우:

```bash
rmem init --target . --preset generic-service --with-knowledge-wiki --with-raw-sources
rmem bootstrap-assess --repo-root . --target docs/knowledge
```

external shared wiki root를 쓸 경우:

```bash
rmem knowledge-init --target <shared-wiki-root>
rmem source-init --target raw
rmem bootstrap-assess --repo-root . --target <shared-wiki-root>
```

`rmem bootstrap-assess`는 아래 네 가지를 먼저 제안한다.

1. top-level canon
  - `CLAUDE.md` or `AGENTS.md`
2. knowledge root
  - repo-local `docs/knowledge/*` or external shared wiki root
3. starter stack
  - `claude-first`, `codex-first`, or none
4. primary flow
  - primary user/operator path vs secondary/admin/debug lane

이 단계에서 low-confidence proposal이나 `Questions For User If Needed`가 남아 있으면,
그 항목만 사용자에게 짧게 확인하고 나머지는 계속 진행한다.

## 1. Broad Bootstrap

처음에는 넓게 부트스트랩한 뒤 나중에 좁히는 편이 빠르다.

```bash
rmem init --target . --preset generic-service --with-knowledge-wiki --with-raw-sources
rmem bootstrap-assess --repo-root . --target docs/knowledge
rmem agent-init --target . --stack claude-first
# or
rmem agent-init --target . --stack codex-first
```

## 2. Runtime Scope Narrowing

`generic-service`는 broad preset이라, 그대로 오래 두면 inventory가 너무 넓다.

첫 pass에서 아래를 한다.

- 실제 entry surface만 남기게 `runtime-memory.config.json`의 `scan_roots`를 좁힌다.
- `docs/`, generated dir, vendor, test path를 `ignore`에 넣는다.
- runtime 아닌 helper path는 과감히 제외한다.

처음 보는 repo에서 제일 흔한 실수는 broad preset을 그대로 장기 운영하는 것이다.

## 3. Runtime Registry First Slice

모든 기능을 한 번에 문서화하려 하지 말고, 상위 3개 정도의 primary runtime slice만 먼저 잡는다.

- `feature_registry.json`
  - 현재 중요한 flow 2~5개만 먼저 등록
- `update_map.json`
  - 실제 변경이 자주 일어나는 path와 필요한 runtime docs를 먼저 연결
- `verification_registry.json`
  - 문서 kind와 최소 verification source부터 채움

첫 pass에서 좋은 후보:

- primary user surface
- main API/runtime entry
- main worker/background runtime

## 4. Knowledge Wiki First Slice

knowledge wiki는 처음부터 세부 note를 많이 만드는 것보다 assessment가 seed 한 starter page를 실제 working canon으로 쓰는 편이 낫다.
source-heavy project라면 raw source lane도 첫날 같이 만든다.

최소한 아래는 첫날 채운다.

- `current_focus.md`
  - 지금 중요한 질문만 짧게
- `areas/project_loop.md`
  - primary user/operator loop
- `areas/production_surface.md`
  - primary surface vs lab/admin/debug split
- `areas/system_contract.md`
  - layer hand-off에서 꼭 살아남아야 하는 context
- `areas/agent_operating_model.md`
  - agent read-order와 update rule
- `decisions/repo_runtime_vs_shared_knowledge.md`
  - runtime truth와 durable knowledge split
- `decisions/single_canon_with_thin_bridges.md`
  - top-level canon choice

starter durable note를 그대로 둘 때도 최소 metadata는 확인한다.

- `status`
- `last_confirmed_at`
- `sources`
- 필요 시 `superseded_by`

이 단계에서 giant `current_focus.md`를 만들기 시작하면 구조는 이미 실패한 것이다.

## 5. Agent Layer Wiring

stack마다 기준이 다르다.

### Claude-first

- top-level canon: `CLAUDE.md`
- thin bridge: `AGENTS.md`
- procedure canon: `.claude/skills/*`

### Codex-first

- top-level canon: `AGENTS.md`
- thin bridge: `CLAUDE.md`
- procedure canon: `.agents/skills/*`
- reminder / guard: `.codex/config.toml`, `.codex/rules/*`

둘 다 공통으로:

- runtime truth는 `docs/flows/runtime/*`
- durable knowledge는 `docs/knowledge/*` 또는 external wiki root
- required runtime doc 판정은 `rmem gate`에 위임

## 6. First Validation Loop

bootstrap 직후 아래를 반드시 한 번 돌린다.

```bash
rmem bootstrap-assess --repo-root . --target <wiki-root>
rmem discover --mode full --write-inventory
rmem verify --mode full
rmem knowledge-verify --target <wiki-root>
rmem knowledge-lint --target <wiki-root>
rmem knowledge-search --target <wiki-root> --query "primary flow"
```

이 단계에서 막히면 scaffold를 더 늘리기 전에 경로/구조부터 바로잡는다.

## 7. Hook / Wrapper / CI Wiring

다음으로는 "어떻게 막을 것인가"를 정한다.

- pre-push hook
- deploy wrapper
- migration wrapper
- CI check

핵심 원칙:

- tool-specific rule 텍스트에 required doc 목록을 복제하지 않는다.
- changed path 계산은 tool이 하더라도 최종 판정은 `rmem gate --paths <changed-paths...>`로 모은다.

## Done Criteria For First Pass

아래가 되면 1차 onboarding은 끝난 것이다.

- top-level canon이 하나로 정해져 있다.
- runtime docs와 knowledge wiki 역할 분리가 명확하다.
- `current_focus.md`가 giant note가 아니다.
- `discover`, `verify`, `knowledge-verify`, `knowledge-lint`가 모두 clean이다.
- raw source lane이 비어도 괜찮지만, source-heavy project면 `raw/inbox`와 `raw/sources` 구분이 있다.
- wrapper, hook, CI 중 적어도 하나가 `rmem gate`를 호출한다.
- starter durable page가 실제 프로젝트 의미로 한 번 이상 채워져 있다.

## Anti-Patterns

- broad preset scan root를 그대로 장기 운영하는 것
- runtime truth를 knowledge wiki에 복사하는 것
- knowledge wiki를 안 쓰고 `current_focus.md`만 길게 키우는 것
- `CLAUDE.md`와 `AGENTS.md`를 둘 다 장문 canon으로 키우는 것
- 모든 change마다 knowledge wiki update를 hard blocker로 강제하는 것
- 아직 primary flow도 안 잡혔는데 feature registry를 모든 파일로 채우는 것

## Related Docs

- `docs/integrations/agent-stack-topologies.md`
- `docs/integrations/claude-first-agent-stack.md`
- `docs/integrations/codex-first-agent-stack.md`
- `docs/integrations/companion-knowledge-wiki.md`
