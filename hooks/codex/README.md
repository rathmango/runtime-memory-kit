# Codex Hook Integration

`runtime-memory-kit`은 Codex hook 로직을 직접 소유하지 않는다.
대신 Codex가 호출할 **공용 gate / closeout command**를 제공한다.
mixed-agent 전체 구조는 `docs/integrations/agent-stack-topologies.md`를 함께 본다.

## 역할 분리

- Claude 정본 프로젝트를 Codex에 붙이는 얇은 브리지는 companion repo `claude-codex-bridge-kit`가 맡는다.
- 이 레포는 runtime memory 문서 세트와 runtime sync gate를 맡는다.

즉 Codex 통합의 권장 구조는 아래와 같다.

1. bridge kit로 `AGENTS.md`, `.agents/skills`, `.codex/config.toml` 최소 브리지를 붙인다.
2. agent layer가 아직 없다면 `rmem agent-init --target . --stack codex-first`로 memory read-order를 붙인다.
3. Codex hook이나 wrapper script에서 `rmem gate`를 호출한다.
4. important change/finding 기록까지 강제하고 싶으면 `rmem closeout open/check/mark`를 같이 붙인다.
5. knowledge wiki를 같이 쓰면 `rmem knowledge-verify`, `rmem knowledge-lint`도 cadence에 넣는다.
6. 주기적으로 `rmem discover --mode full --write-inventory`, `rmem verify --mode full`을 돈다.

## 최소 호출 패턴

pre-tool, pre-push, deploy wrapper 같은 실행단에서 **같은 변경셋의 path 전체**를 `rmem gate`에 넘긴다.
important change closeout을 강제하고 싶다면 같은 path 집합으로 `rmem closeout check`도 같이 호출한다.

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

- `mark --paths`를 쓰면 generic wrapper가 note path를 직접 알 필요가 없다.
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

## `rmem gate`가 하는 일

`rmem gate`는 아래를 순서대로 수행한다.

1. 변경 path 중 runtime candidate를 추린다.
2. targeted discovery로 미등록 runtime surface를 막는다.
3. `update_map.json`에서 필요한 문서 집합을 계산한다.
4. 같은 변경셋에 필요한 runtime 문서와 episode 문서가 포함됐는지 본다.
5. 문서가 다 있으면 `rmem verify --mode minimal`을 같은 문서 집합에 대해 실행한다.

## 권장 전략

- hook은 `rmem` CLI만 호출하고, project-specific rule을 재하드코딩하지 않는다.
- mandatory doc 계산은 `update_map.json`이 맡고, hook은 실행 순서만 강제한다.
- raw push / deploy / migration 차단은 Codex rule 또는 wrapper script가 맡고, runtime doc sync 판정은 `rmem gate`가 맡는다.
- important change 기록이 필요한 프로젝트라면 `rmem closeout open/check/mark`를 companion knowledge wiki 위에 추가하고, raw `git commit`보다 wrapper path를 우선한다.
- operation note, journal, deploy wrapper는 이 레포가 아니라 project integration layer에서 처리한다.

## Mixed Service 권장 패턴

- runtime truth는 repo `docs/flows/runtime/*`에 둔다.
- durable product/algorithm reasoning은 `docs/knowledge/*` 또는 external shared wiki root에 둔다.
- 외부 Obsidian, operation journal, deploy log는 별도 adapter 또는 wrapper에서 다룬다.
- Codex hook은 얇게 유지하고 `rmem gate`와 필요 시 `rmem closeout check` 호출만 담당하게 한다.
- 전체 stale audit는 hook이 아니라 사람이 `rmem verify --mode full`로 별도 실행한다.

## 같이 보면 좋은 문서

- `docs/integrations/codex-first-agent-stack.md`
- `docs/integrations/agent-stack-topologies.md`
- `docs/integrations/unknown-repo-onboarding.md`
