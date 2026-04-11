# Claude-first Agent Stack with runtime-memory-kit

이 문서는 `CLAUDE.md`, `.claude/skills/*`, `.claude/agents/*`를 정본으로 쓰는 프로젝트가
Claude Code, Codex, Cursor를 함께 쓸 때 `runtime-memory-kit`를 어디에 붙여야 하는지 정리한다.

broader mixed-agent guidance는 `agent-stack-topologies.md`를 함께 본다.

핵심은 두 가지다.

- 정본 브리지는 얇게 유지한다.
- runtime doc sync 판정은 공용 gate로 모은다.
- product / algorithm / experiment 지식은 runtime truth와 별도 companion wiki로 둔다.
- important change/finding closeout은 companion knowledge wiki의 `experiments/*` note와 `rmem closeout`으로 분리한다.

## 한 문장 권장안

- **Claude 정본 브리지는 `claude-codex-bridge-kit`, runtime doc gate는 `runtime-memory-kit`로 분리한다.**

## 역할 분리

| 레이어 | 담당 레포/위치 | 역할 |
| --- | --- | --- |
| 상위 정책 정본 | `CLAUDE.md` | 프로젝트 헌법 |
| 반복 절차 | `.claude/skills/*` | backup, deploy, push 같은 런북 |
| 역할 playbook | `.claude/agents/*` | classifier, reviewer, writer 같은 역할 문서 |
| Codex 브리지 | `claude-codex-bridge-kit` | `AGENTS.md`, `.agents/skills`, `.codex/` 최소 연결 |
| runtime truth | `docs/flows/runtime/*` | 현재 clone/branch runtime docs |
| runtime gate | `rmem gate` | 같은 변경셋에 필요한 문서가 들어왔는지 검사 |
| companion knowledge wiki | `docs/knowledge/*` 또는 외부 Obsidian/wiki root | product, algorithm, experiment, decision의 durable synthesis |
| closeout lifecycle | `rmem closeout` + `experiments/*` | 중요한 change/finding 기록과 local/commit/push/deploy/migration 상태 추적 |
| optional agent memory starter | `rmem agent-init` | claude-first memory read-order starter |
| 전체 audit | `rmem discover --mode full`, `rmem verify --mode full` | coverage / stale 점검 |

## 환경별 권장 패턴

### 1. Claude Code only

- `CLAUDE.md`, `.claude/skills/*`, `.claude/agents/*`를 그대로 정본으로 유지한다.
- agent layer가 아직 없다면 `rmem agent-init --target .`으로 minimal memory starter를 붙일 수 있다.
- `rmem init`으로 runtime memory 세트를 생성한다.
- product/algorithm memory가 중요하면 `rmem init --with-knowledge-wiki`나 `rmem knowledge-init`으로 companion wiki를 붙인다.
- unknown repo면 `rmem bootstrap-assess --repo-root . --target <wiki-root>`를 먼저 돌려 knowledge root / primary flow / canon proposal을 만든다.
- commit / push / deploy / migration wrapper에서 `rmem gate --paths <changed-paths...>`를 호출한다.
- 중요한 change/finding 기록까지 강제하고 싶으면 같은 wrapper에서 `rmem closeout open/check/mark`를 같이 호출한다.

### 2. Codex only

- Claude 정본이 없는 프로젝트면 bridge kit 없이도 `runtime-memory-kit`만 바로 쓸 수 있다.
- Claude 정본이 이미 있는 프로젝트면 `claude-codex-bridge-kit`를 먼저 붙인다.
- agent layer starter가 필요하면 `rmem agent-init --target .` 결과를 참고해 `AGENTS.md`, `CLAUDE.md`, skill read-order를 만든다.
- Codex hook / wrapper는 `rmem gate`만 호출하게 얇게 둔다.
- important change lifecycle까지 추적하고 싶으면 `rmem closeout open/check/mark`를 같이 붙인다.
- companion knowledge wiki는 Codex가 읽게 해도 되지만, hook 차단 로직에 같은 규칙을 하드코딩하지 않는다.

### 3. Claude Code + Codex

- 정본은 Claude 쪽으로 고정한다.
- Codex는 bridge kit로 얇게 붙인다.
- runtime gate는 둘 다 같은 `rmem gate`를 호출하게 맞춘다.
- companion knowledge wiki는 둘 다 읽어도 되지만 runtime gate와 역할을 섞지 않는다.
- unknown repo면 `bootstrap_assessment.md`를 먼저 읽고 low-confidence proposal만 사용자에게 확인한다.
- companion knowledge wiki는 `rmem knowledge-lint`로 운영 lint를 돌리고, `current_focus.md` giant note를 방치하지 않는다.
- 이 구조면 `CLAUDE.md`와 `AGENTS.md`를 둘 다 장문 정본으로 키우는 drift를 피할 수 있다.

### 4. Cursor + Claude/Codex 혼합

- Cursor rule은 상위 정책과 실행 타이밍을 기억시키는 층으로 둔다.
- 실제 차단은 repo script, pre-push hook, deploy wrapper, CI에서 `rmem gate`를 실행해 맡긴다.
- `.cursor/rules`에 runtime required doc 목록을 직접 하드코딩하지 않는다.

## 자동화에서 무엇이 자동이고 무엇이 아닌가

### 자동으로 두기 좋은 것

- changed path 집합을 `rmem gate`에 넘겨 same-changeset runtime doc sync를 검사
- periodic full coverage / stale audit
- wrapper script 수준의 commit / push / deploy / migration 차단

### 자동으로 두지 않는 것이 좋은 것

- `CLAUDE.md`를 다른 형식으로 자동 변환
- `.claude/skills/*`를 `.agents/skills`로 복붙 복제
- `.claude/agents/*` 전체를 한 번에 native custom agent로 승격
- 모든 code change를 companion knowledge wiki update로 자동 강제

## 추천 도입 순서

1. `CLAUDE.md`와 `.claude/*`를 정본으로 확정한다.
2. Codex까지 같이 쓰면 `claude-codex-bridge-kit`로 얇은 브리지를 붙인다.
3. `rmem init`으로 runtime memory 기본 세트를 만든다.
4. product/algorithm/experiment knowledge가 중요하면 `rmem init --with-knowledge-wiki` 또는 `rmem knowledge-init`을 추가한다.
5. unknown repo면 `rmem bootstrap-assess --repo-root <project-root> --target <wiki-root>`를 실행한다.
6. agent layer starter가 필요하면 assessment proposal을 보고 `rmem agent-init --target .` 또는 `rmem init --with-agent-stack`을 추가한다.
7. `rmem knowledge-verify --target <wiki-root>`, `rmem knowledge-lint --target <wiki-root>`를 lint cadence에 넣는다.
8. `feature_registry.json`과 `update_map.json`을 프로젝트 기준으로 채운다.
9. commit / push / deploy / migration wrapper에서 `rmem gate --paths <changed-paths...>`를 호출한다.
10. 중요한 change/finding을 release lifecycle까지 추적하고 싶으면 `rmem closeout open/check/mark`를 같은 wrapper에 붙인다.
11. 주기적으로 `rmem discover --mode full --write-inventory`, `rmem verify --mode full`을 실행한다.

## 최소 명령 예시

```bash
rmem init --target . --preset generic-service --with-knowledge-wiki
rmem bootstrap-assess --repo-root . --target @auto
rmem agent-init --target . --stack claude-first
rmem knowledge-verify --repo-root . --target @auto
rmem knowledge-lint --repo-root . --target @auto
rmem closeout open --target @auto --repo-root . --title "Cache restore fix" --paths web/src/app/page.tsx api/main.py

rmem gate --paths \
  web/src/app/page.tsx \
  api/main.py \
  docs/flows/flow_overview.md \
  docs/flows/runtime/current_runtime.md \
  docs/flows/runtime/verification_registry.json \
  docs/flows/runtime/flows/local_console_shell.md
rmem closeout check --target @auto --repo-root . --paths web/src/app/page.tsx api/main.py --require-delivery-status implemented_local

rmem discover --mode full --write-inventory
rmem verify --mode full
```

## 권장 Closeout Wrapper Pattern

generic wrapper가 note path를 직접 저장하지 않게 하려면 `mark --paths`를 기준으로 구성한다.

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

- deploy / migration도 같은 패턴으로 붙인다.
- deploy / migration pre-check의 최소 `delivery_status`는 보통 `implemented_local`이면 충분하다.
- `mark`는 성공 직후 closeout note를 다시 쓰므로 working tree에 note가 modified 상태로 남을 수 있다. 이 후속 docs-sync commit 여부는 project integration layer가 결정한다.

## Companion Wiki Rule

- runtime docs는 "서비스가 지금 어떻게 굴러가나"의 정본이다.
- companion knowledge wiki는 "왜 이렇게 이해하고 있나 / 무엇을 배웠나 / 다음에 무엇을 확인해야 하나"의 durable synthesis 정본이다.
- cross-project visibility가 중요하면 companion wiki는 shared vault 안 실제 markdown으로 존재해야 한다.
- 로컬 repo 절대경로를 가리키는 bridge note만으로는 shared visibility를 보장하지 못한다.
- 여러 clone/branch가 동시에 열릴 수 있으므로 companion wiki를 branch-local current runtime mirror로 쓰지 않는다.
- clone 없이 기준 상태를 보여줘야 하면 chosen branch snapshot을 별도 publish한다.
- `rmem agent-init`은 full project constitution generator가 아니라 memory read-order starter다.

## 같이 보면 좋은 문서

- `README.md`
- `docs/integrations/codex-first-agent-stack.md`
- `docs/integrations/agent-stack-topologies.md`
- `docs/integrations/unknown-repo-onboarding.md`
- `hooks/codex/README.md`
- `hooks/claude-code/README.md`
- `hooks/cursor/README.md`
- `docs/integrations/companion-knowledge-wiki.md`
