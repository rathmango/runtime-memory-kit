# Codex-first Agent Stack with runtime-memory-kit

이 문서는 `AGENTS.md`, `.agents/skills/*`, `.codex/*`를 중심으로 쓰는 프로젝트가
Codex, Claude Code, Cursor를 함께 쓸 때 `runtime-memory-kit`를 어디에 붙여야 하는지 정리한다.

broader mixed-agent guidance는 `agent-stack-topologies.md`를 함께 본다.

핵심은 세 가지다.

- top-level canon은 `AGENTS.md` 하나로 고정한다.
- `CLAUDE.md`와 Cursor rule은 thin bridge로 유지한다.
- runtime doc sync 판정은 tool-specific rule에 복제하지 말고 `rmem gate`에 모은다.
- important change/finding closeout은 companion knowledge wiki의 `experiments/*` note와 `rmem closeout`으로 분리한다.

## 한 문장 권장안

- **Codex 정본 브리지는 `AGENTS.md`, runtime doc gate는 `runtime-memory-kit`, durable reasoning은 companion knowledge wiki로 분리한다.**

## 역할 분리

| 레이어 | 담당 위치 | 역할 |
| --- | --- | --- |
| 상위 정책 정본 | `AGENTS.md` | 프로젝트 canon |
| 반복 절차 | `.agents/skills/*` | runtime / knowledge read-order 같은 반복 절차 |
| Codex reminder / guard | `.codex/config.toml`, `.codex/rules/*` | 정본 위치와 실행 타이밍을 기억시키는 보조 레이어 |
| Claude 브리지 | `CLAUDE.md` | Claude가 같은 정본을 읽게 하는 얇은 진입점 |
| runtime truth | `docs/flows/runtime/*` | 현재 clone/branch runtime docs |
| runtime gate | `rmem gate` | 같은 변경셋에 필요한 문서가 들어왔는지 검사 |
| companion knowledge wiki | `docs/knowledge/*` 또는 외부 Obsidian/wiki root | product, algorithm, experiment, decision의 durable synthesis |
| closeout lifecycle | `rmem closeout` + `experiments/*` | 중요한 change/finding 기록과 local/commit/push/deploy/migration 상태 추적 |
| optional agent memory starter | `rmem agent-init --stack codex-first` | codex-first memory read-order starter |
| 전체 audit | `rmem discover --mode full`, `rmem verify --mode full` | coverage / stale 점검 |

## 권장 패턴

### 1. Codex only

- `AGENTS.md`를 정본으로 유지한다.
- procedure canon은 `.agents/skills/*`에 둔다.
- `.codex/config.toml`, `.codex/rules/*`는 reminder/guard layer로 유지한다.
- `rmem init`으로 runtime memory 세트를 생성한다.
- product/algorithm memory가 중요하면 `rmem init --with-knowledge-wiki`나 `rmem knowledge-init`으로 companion wiki를 붙인다.
- unknown repo면 `rmem bootstrap-assess --repo-root . --target <wiki-root>`를 먼저 돌려 knowledge root / primary flow / canon proposal을 만든다.
- agent layer starter가 아직 없다면 `rmem agent-init --target . --stack codex-first`를 붙일 수 있다.

### 2. Codex + Claude Code

- 정본은 `AGENTS.md`로 고정한다.
- `CLAUDE.md`는 같은 canon을 가리키는 얇은 bridge로 둔다.
- runtime gate는 둘 다 같은 `rmem gate`를 호출하게 맞춘다.
- companion knowledge wiki는 둘 다 읽어도 되지만 runtime gate와 역할을 섞지 않는다.
- unknown repo면 `bootstrap_assessment.md`를 먼저 읽고 low-confidence proposal만 사용자에게 확인한다.

### 3. Codex + Cursor

- `.codex/rules/*`와 `.cursor/rules/*`는 둘 다 reminder/guard layer다.
- 실제 hard block은 wrapper, hook, CI에서 `rmem gate`를 실행해 맡긴다.
- important change 기록까지 강제하고 싶으면 같은 실행단에서 `rmem closeout check`도 같이 호출한다.
- runtime required doc 목록을 `.codex/rules/*`나 `.cursor/rules/*`에 직접 하드코딩하지 않는다.

## 추천 도입 순서

1. `AGENTS.md`를 top-level canon으로 확정한다.
2. `CLAUDE.md`를 thin bridge로 둔다.
3. `rmem init`으로 runtime memory 기본 세트를 만든다.
4. product/algorithm/experiment knowledge가 중요하면 `rmem init --with-knowledge-wiki` 또는 `rmem knowledge-init`을 추가한다.
5. unknown repo면 `rmem bootstrap-assess --repo-root <project-root> --target <wiki-root>`를 실행한다.
6. `rmem init --with-agent-stack --agent-stack codex-first` 또는 `rmem agent-init --stack codex-first`로 starter를 붙인다.
7. `rmem knowledge-verify --target <wiki-root>`, `rmem knowledge-lint --target <wiki-root>`를 cadence에 넣는다.
8. commit / push / deploy / migration wrapper, hook, CI에서 `rmem gate --paths <changed-paths...>`를 호출하게 맞춘다.
9. 중요한 change/finding을 release lifecycle까지 추적하고 싶으면 `rmem closeout open/check/mark`를 같은 wrapper에 붙인다.
10. 주기적으로 `rmem discover --mode full --write-inventory`, `rmem verify --mode full`을 실행한다.

## 최소 명령 예시

```bash
rmem init --target . --preset generic-service --with-knowledge-wiki
rmem bootstrap-assess --repo-root . --target @auto
rmem agent-init --target . --stack codex-first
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
```

## 권장 Closeout Wrapper Pattern

generic wrapper는 note path를 직접 알지 않아도 되게 `mark --paths`를 기준으로 잡는 편이 좋다.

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

## Important Boundaries

- `rmem agent-init --stack codex-first`는 full project constitution generator가 아니다.
- built-in starter는 runtime/knowledge memory read-order와 top-level canon split을 빨리 붙이기 위한 scaffold다.
- 이미 rich `AGENTS.md`, `.agents/skills/*`, `.codex/*` 레이어가 있으면 결과 파일을 통째로 덮어쓰기보다 memory section만 merge 하는 편이 낫다.

## Related Docs

- `docs/integrations/agent-stack-topologies.md`
- `hooks/codex/README.md`
- `hooks/cursor/README.md`
- `docs/integrations/companion-knowledge-wiki.md`
