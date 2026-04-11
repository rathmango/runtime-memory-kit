# runtime-memory-kit

`runtime-memory-kit`은 코드베이스의 runtime surface를 문서화하고 drift를 점검하기 위한 설정 중심 툴킷이다.

## 목표

- 프로젝트별 `flow_overview`, `runtime/current_runtime`, `flows/*`, `entities/*` 같은 문서 구조를 빠르게 부트스트랩한다.
- 새 runtime surface가 문서 없이 들어오는지를 `discover`로 잡는다.
- 문서 구조, registry, stale 상태를 `verify`로 점검한다.
- feature 단위 flow/entity 초안을 `scaffold`로 생성한다.
- 변경 path 집합을 기준으로 같은 변경셋에 필요한 runtime 문서가 들어왔는지를 `gate`로 검사한다.

## 핵심 원칙

- 엔진은 공용 레포에 둔다.
- 프로젝트별 차이는 `runtime-memory.config.json`과 registry JSON에만 둔다.
- Supabase, Codex hook, Obsidian은 core가 아니라 adapter 또는 integration layer로 본다.
- deploy wrapper, operation journal, external dev memory도 core가 아니라 integration layer로 본다.

## 빠른 시작

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

rmem init --list-presets
rmem init --target /path/to/project --preset react-supabase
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

## CLI

### `rmem init`

프로젝트에 runtime memory 기본 뼈대를 만든다.

```bash
rmem init --list-presets
rmem init --target . --preset react-supabase
rmem init --target . --preset generic-service
```

`generic-service` preset은 mixed service / polyglot repo에서 시작점으로 쓰는 broad bootstrap이다.
실제로 운영할 때는 scan root를 프로젝트에 맞게 좁혀서 쓰는 것을 권장한다.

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

## 파일 역할

- `runtime-memory.config.json`
  - 경로, scan root, ignore rule, verify section rule 같은 프로젝트 레벨 설정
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

## 현재 포함 범위

- config-driven filesystem scanning
- config-driven inventory scanning
- feature discovery coverage audit
- runtime doc structure verification
- flow/entity scaffold generation
- shared runtime doc sync gate (`rmem gate`)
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
```

## Custom Service Bootstrap

Next.js + FastAPI + worker 같은 mixed service에서는 아래 흐름을 권장한다.

1. `rmem init --target /path/to/project --preset generic-service`
2. broad scan root를 프로젝트의 실제 진입점 위주로 좁힌다.
3. 코드 파일 외 runtime surface는 `surface_inventory.json`에 추가한다.
4. `feature_registry.json`과 `update_map.json`으로 문서 요구사항을 고정한다.
5. deploy wrapper, Obsidian, operation memory 같은 것은 project integration layer에서 처리한다.

`examples/minimal-service-runtime/`는 위 패턴의 최소 예제다.

## Companion Integrations

이 레포는 runtime memory와 runtime sync gate를 담당한다.
Claude 정본 프로젝트를 Codex에 붙이는 얇은 브리지는 companion repo `rathmango/claude-codex-bridge-kit`가 맡는 쪽을 권장한다.

- bridge kit: `CLAUDE.md`, `.claude/skills/*`, `AGENTS.md`, `.codex/`의 얇은 연결
- runtime-memory-kit: `flow_overview`, `runtime/*`, `feature_registry`, `update_map`, `verification_registry`, `rmem gate`

추천 조합은 아래와 같다.

1. Claude 정본 프로젝트면 먼저 bridge kit로 `AGENTS.md`, `.agents/skills`, `.codex/` 최소 브리지를 붙인다.
2. 그 다음 이 레포의 `rmem gate`를 Codex / Claude Code / Cursor의 hook, wrapper script, pre-push gate에서 호출한다.
3. 주기적으로 `rmem discover --mode full --write-inventory`, `rmem verify --mode full`로 전체 audit를 돈다.

환경별 가이드는 아래 문서를 본다.

- `hooks/codex/README.md`
- `hooks/claude-code/README.md`
- `hooks/cursor/README.md`
- `docs/integrations/claude-first-agent-stack.md`

## 다음 확장 포인트

- Supabase MCP inventory sync adapter
- GitHub Actions 예제
- registry schema validation 강화
