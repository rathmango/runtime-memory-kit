# Cursor Integration

Cursor에서는 `.cursor/rules/*.mdc`가 instruction layer다.
하지만 runtime doc sync를 **실제로 강제**하려면 rule 텍스트만으로는 부족하고, 실행단에서 `rmem gate`를 호출하는 구조가 필요하다.
mixed-agent 전체 구조는 `docs/integrations/agent-stack-topologies.md`를 함께 본다.

## 권장 구조

- 프로젝트의 runtime truth는 `docs/flows/runtime/*`에 둔다.
- durable product/algorithm reasoning은 `docs/knowledge/*` 또는 external shared wiki root에 둔다.
- Cursor project rule은 "언제 `rmem gate`를 실행해야 하는가"를 설명하는 얇은 규칙으로 둔다.
- 실제 차단은 push / deploy / migration wrapper, pre-push hook, repo script, CI 같은 실행단에서 한다.

## 최소 실행 패턴

```bash
rmem gate --paths <changed-paths...>
```

예시:

```bash
rmem gate --paths \
  web/src/app/page.tsx \
  api/main.py \
  docs/flows/flow_overview.md \
  docs/flows/runtime/current_runtime.md \
  docs/flows/runtime/verification_registry.json \
  docs/flows/runtime/flows/local_console_shell.md
```

## 왜 rule만으로 끝내지 않는가

- rule은 "기억하게 하는 계층"이지, 항상 같은 품질로 실행을 막는 계층은 아니다.
- 특히 push / deploy / migration 같은 고위험 동작은 실제 실행 전에 deterministic하게 막는 쪽이 낫다.
- 그래서 Cursor 쪽에서는 `.cursor/rules`를 얇게 두고, 같은 repo script나 hook에서 `rmem gate`를 호출하는 구조를 권장한다.

## Claude-first 또는 Codex-first 프로젝트와 같이 쓸 때

- 정본이 `CLAUDE.md`, `.claude/skills/*`, `.claude/agents/*`라면, 그 브리지는 `claude-codex-bridge-kit`가 맡는다.
- 정본이 `AGENTS.md`, `.agents/skills/*`, `.codex/*`라면, Cursor는 그 정본을 다시 복사하지 말고 reminder layer만 둔다.
- 어느 경우든 Cursor는 정본을 다시 복사하지 말고, 필요한 최소 rule만 둔다.
- runtime-memory-kit는 Cursor rule 정본 레포가 아니라 runtime gate/toolkit 레포로 본다.

## 운영 원칙

- `.cursor/rules`에는 상위 정책과 실행 타이밍만 둔다.
- runtime required doc 계산은 `update_map.json`이 맡고, Cursor rule 안에 하드코딩하지 않는다.
- giant `current_focus` drift와 starter page missing 상태는 `rmem knowledge-verify`, `rmem knowledge-lint`로 본다.
- 전체 stale audit는 `rmem verify --mode full`, 전체 coverage audit는 `rmem discover --mode full --write-inventory`로 별도 실행한다.

## 같이 보면 좋은 문서

- `docs/integrations/agent-stack-topologies.md`
- `docs/integrations/codex-first-agent-stack.md`
- `docs/integrations/claude-first-agent-stack.md`
- `docs/integrations/unknown-repo-onboarding.md`
