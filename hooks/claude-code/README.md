# Claude Code Integration

`runtime-memory-kit`은 Claude Code 자체의 정본 문서 구조를 바꾸지 않는다.
Claude Code에서는 보통 아래 구조를 그대로 유지하는 것이 맞다.

- `CLAUDE.md`
- `.claude/skills/*`
- `.claude/agents/*`

이 레포가 맡는 일은 **runtime memory 문서 세트**와 **runtime sync gate**다.

## 권장 구조

### Claude Code only

- `CLAUDE.md`를 정본으로 유지한다.
- `rmem init`으로 `docs/flows/runtime/*` 세트를 만든다.
- push / deploy / migration wrapper에서 `rmem gate --paths <changed-paths...>`를 호출한다.

### Claude Code + Codex

- Claude 정본 프로젝트를 Codex에 붙일 때는 companion repo `claude-codex-bridge-kit`를 먼저 쓴다.
- 그 다음 Claude Code와 Codex가 **같은 runtime memory 문서 세트**를 공유하게 한다.
- 두 환경 모두 같은 변경셋 path를 기준으로 `rmem gate`를 호출하게 맞춘다.

## 최소 호출 패턴

```bash
rmem gate --paths <changed-paths...>
```

예시:

```bash
rmem gate --paths \
  src/pages/Checkout.tsx \
  docs/flows/flow_overview.md \
  docs/flows/runtime/current_runtime.md \
  docs/flows/runtime/verification_registry.json \
  docs/flows/runtime/flows/purchase_checkout.md \
  docs/flows/runtime/entities/functions/create-checkout-session.md
```

## 운영 원칙

- Claude Code 쪽 상위 정책은 `CLAUDE.md`에 둔다.
- 반복 절차는 `.claude/skills/*`에 둔다.
- 역할 playbook은 `.claude/agents/*`에 둔다.
- runtime doc sync 판정은 hook 안에 하드코딩하지 말고 `rmem gate`에 위임한다.
- 전체 stale audit는 자동 hook이 아니라 `rmem verify --mode full`로 주기적으로 돈다.

## 중요한 경계

- 이 레포는 Claude Code 설정 파일을 대신 생성하지 않는다.
- 이 레포는 `CLAUDE.md`와 `.claude/*`를 다른 형식으로 변환하지 않는다.
- Claude 정본을 Codex에도 그대로 읽게 붙이는 얇은 브리지는 companion repo가 맡고, 이 레포는 runtime 문서와 gate를 맡는다.
