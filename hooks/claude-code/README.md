# Claude Code Integration

`runtime-memory-kit`은 Claude Code 자체의 정본 문서 구조를 바꾸지 않는다.
Claude Code에서는 보통 아래 구조를 그대로 유지하는 것이 맞다.

- `CLAUDE.md`
- `.claude/skills/*`
- `.claude/agents/*`

이 레포가 맡는 일은 **runtime memory 문서 세트**, **runtime sync gate**, 그리고 optional **closeout lifecycle command**다.
mixed-agent 전체 구조는 `docs/integrations/agent-stack-topologies.md`를 함께 본다.

## 권장 구조

### Claude Code only

- `CLAUDE.md`를 정본으로 유지한다.
- agent layer가 아직 없다면 `rmem agent-init --target .`으로 minimal memory starter를 붙일 수 있다.
- `rmem init`으로 `docs/flows/runtime/*` 세트를 만든다.
- product/algorithm memory가 중요하면 `rmem init --with-knowledge-wiki` 또는 `rmem knowledge-init`으로 companion wiki를 붙인다.
- commit / push / deploy / migration wrapper에서 `rmem gate --paths <changed-paths...>`를 호출한다.
- important change/finding 기록까지 강제하고 싶으면 같은 wrapper에서 `rmem closeout open/check/mark`를 같이 호출한다.

### Claude Code + Codex

- Claude 정본 프로젝트를 Codex에 붙일 때는 companion repo `claude-codex-bridge-kit`를 먼저 쓴다.
- 그 다음 Claude Code와 Codex가 **같은 runtime memory 문서 세트**를 공유하게 한다.
- 두 환경 모두 같은 변경셋 path를 기준으로 `rmem gate`를 호출하게 맞춘다.
- 중요한 change/finding을 release lifecycle까지 추적하고 싶으면 두 환경 모두 `rmem closeout open/check/mark`를 같이 쓴다.

## 최소 호출 패턴

```bash
rmem gate --paths <changed-paths...>
rmem closeout check --target @auto --repo-root . --paths <changed-paths...>
```

권장 wrapper 패턴:

```bash
# commit
rmem gate --paths <changed-paths...>
rmem closeout check --target @auto --repo-root . --paths <changed-paths...> --require-delivery-status implemented_local
git commit ...
rmem closeout mark --target @auto --repo-root . --paths <changed-paths...> --delivery-status committed --commit HEAD

# push
rmem closeout check --target @auto --repo-root . --paths <changed-paths...> --require-delivery-status committed
git push origin main
rmem closeout mark --target @auto --repo-root . --paths <changed-paths...> --delivery-status pushed --push-ref origin/main
```

- `mark --paths`를 쓰면 generic wrapper가 note path를 몰라도 된다.
- deploy / migration도 같은 패턴으로 붙인다.
- `mark`는 성공 직후 closeout note를 다시 쓰므로 working tree에 note가 modified 상태로 남을 수 있다.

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
- important change/finding 기록이 필요한 프로젝트라면 `rmem closeout open/check/mark`를 companion knowledge wiki 위에 추가하고, raw `git commit`보다 wrapper path를 우선한다.
- knowledge wiki giant note drift는 `rmem knowledge-verify`, `rmem knowledge-lint`로 운영 점검한다.
- 전체 stale audit는 자동 hook이 아니라 `rmem verify --mode full`로 주기적으로 돈다.

## 중요한 경계

- 이 레포는 full project constitution을 대신 생성하지 않는다.
- 다만 `rmem agent-init`으로 runtime/knowledge memory starter는 제공할 수 있다.
- Claude 정본을 Codex에도 그대로 읽게 붙이는 얇은 브리지는 companion repo가 맡고, 이 레포는 runtime 문서와 gate를 맡는다.

## 같이 보면 좋은 문서

- `docs/integrations/claude-first-agent-stack.md`
- `docs/integrations/codex-first-agent-stack.md`
- `docs/integrations/agent-stack-topologies.md`
- `docs/integrations/unknown-repo-onboarding.md`
