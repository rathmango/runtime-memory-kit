# runtime-memory-kit

`runtime-memory-kit`은 코드베이스의 runtime surface를 문서화하고 drift를 점검하기 위한 설정 중심 툴킷이다.

## 목표

- 프로젝트별 `flow_overview`, `runtime/current_runtime`, `flows/*`, `entities/*` 같은 문서 구조를 빠르게 부트스트랩한다.
- 새 runtime surface가 문서 없이 들어오는지를 `discover`로 잡는다.
- 문서 구조, registry, stale 상태를 `verify`로 점검한다.
- feature 단위 flow/entity 초안을 `scaffold`로 생성한다.

## 핵심 원칙

- 엔진은 공용 레포에 둔다.
- 프로젝트별 차이는 `runtime-memory.config.json`과 registry JSON에만 둔다.
- Supabase, Codex hook, Obsidian은 core가 아니라 adapter 또는 integration layer로 본다.

## 빠른 시작

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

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
rmem init --target . --preset react-supabase
```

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

## 현재 포함 범위

- config-driven filesystem scanning
- config-driven inventory scanning
- feature discovery coverage audit
- runtime doc structure verification
- flow/entity scaffold generation
- React + Supabase용 기본 preset

## 검증된 흐름

현재 레포에는 `examples/minimal-react-supabase/` 예제가 포함되어 있고, 아래 흐름을 실제로 통과했다.

```bash
rmem scaffold --repo-root examples/minimal-react-supabase --feature-id purchase_checkout --register
rmem scaffold --repo-root examples/minimal-react-supabase --feature-id payment_webhook --register
rmem scaffold --repo-root examples/minimal-react-supabase --feature-id auth_entry --register
rmem scaffold --repo-root examples/minimal-react-supabase --feature-id admin_dashboard_shell --register
rmem discover --repo-root examples/minimal-react-supabase --mode full --write-inventory
rmem verify --repo-root examples/minimal-react-supabase --mode full
```

## 다음 확장 포인트

- Codex / Claude hook installer
- Supabase MCP inventory sync adapter
- GitHub Actions 예제
- registry schema validation 강화
