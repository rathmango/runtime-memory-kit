# Claude-first Agent Stack with runtime-memory-kit

이 문서는 `CLAUDE.md`, `.claude/skills/*`, `.claude/agents/*`를 정본으로 쓰는 프로젝트가
Claude Code, Codex, Cursor를 함께 쓸 때 `runtime-memory-kit`를 어디에 붙여야 하는지 정리한다.

핵심은 두 가지다.

- 정본 브리지는 얇게 유지한다.
- runtime doc sync 판정은 공용 gate로 모은다.

## 한 문장 권장안

- **Claude 정본 브리지는 `claude-codex-bridge-kit`, runtime doc gate는 `runtime-memory-kit`로 분리한다.**

## 역할 분리

| 레이어 | 담당 레포/위치 | 역할 |
| --- | --- | --- |
| 상위 정책 정본 | `CLAUDE.md` | 프로젝트 헌법 |
| 반복 절차 | `.claude/skills/*` | backup, deploy, push 같은 런북 |
| 역할 playbook | `.claude/agents/*` | classifier, reviewer, writer 같은 역할 문서 |
| Codex 브리지 | `claude-codex-bridge-kit` | `AGENTS.md`, `.agents/skills`, `.codex/` 최소 연결 |
| runtime truth | `docs/flows/runtime/*` | 현재 runtime canonical docs |
| runtime gate | `rmem gate` | 같은 변경셋에 필요한 문서가 들어왔는지 검사 |
| 전체 audit | `rmem discover --mode full`, `rmem verify --mode full` | coverage / stale 점검 |

## 환경별 권장 패턴

### 1. Claude Code only

- `CLAUDE.md`, `.claude/skills/*`, `.claude/agents/*`를 그대로 정본으로 유지한다.
- `rmem init`으로 runtime memory 세트를 생성한다.
- push / deploy / migration wrapper에서 `rmem gate --paths <changed-paths...>`를 호출한다.

### 2. Codex only

- Claude 정본이 없는 프로젝트면 bridge kit 없이도 `runtime-memory-kit`만 바로 쓸 수 있다.
- Claude 정본이 이미 있는 프로젝트면 `claude-codex-bridge-kit`를 먼저 붙인다.
- Codex hook / wrapper는 `rmem gate`만 호출하게 얇게 둔다.

### 3. Claude Code + Codex

- 정본은 Claude 쪽으로 고정한다.
- Codex는 bridge kit로 얇게 붙인다.
- runtime gate는 둘 다 같은 `rmem gate`를 호출하게 맞춘다.
- 이 구조면 `CLAUDE.md`와 `AGENTS.md`를 둘 다 장문 정본으로 키우는 drift를 피할 수 있다.

### 4. Cursor + Claude/Codex 혼합

- Cursor rule은 상위 정책과 실행 타이밍을 기억시키는 층으로 둔다.
- 실제 차단은 repo script, pre-push hook, deploy wrapper, CI에서 `rmem gate`를 실행해 맡긴다.
- `.cursor/rules`에 runtime required doc 목록을 직접 하드코딩하지 않는다.

## 자동화에서 무엇이 자동이고 무엇이 아닌가

### 자동으로 두기 좋은 것

- changed path 집합을 `rmem gate`에 넘겨 same-changeset runtime doc sync를 검사
- periodic full coverage / stale audit
- wrapper script 수준의 push / deploy / migration 차단

### 자동으로 두지 않는 것이 좋은 것

- `CLAUDE.md`를 다른 형식으로 자동 변환
- `.claude/skills/*`를 `.agents/skills`로 복붙 복제
- `.claude/agents/*` 전체를 한 번에 native custom agent로 승격

## 추천 도입 순서

1. `CLAUDE.md`와 `.claude/*`를 정본으로 확정한다.
2. Codex까지 같이 쓰면 `claude-codex-bridge-kit`로 얇은 브리지를 붙인다.
3. `rmem init`으로 runtime memory 기본 세트를 만든다.
4. `feature_registry.json`과 `update_map.json`을 프로젝트 기준으로 채운다.
5. push / deploy / migration wrapper에서 `rmem gate --paths <changed-paths...>`를 호출한다.
6. 주기적으로 `rmem discover --mode full --write-inventory`, `rmem verify --mode full`을 실행한다.

## 최소 명령 예시

```bash
rmem init --target . --preset generic-service

rmem gate --paths \
  web/src/app/page.tsx \
  api/main.py \
  docs/flows/flow_overview.md \
  docs/flows/runtime/current_runtime.md \
  docs/flows/runtime/verification_registry.json \
  docs/flows/runtime/flows/local_console_shell.md

rmem discover --mode full --write-inventory
rmem verify --mode full
```

## 같이 보면 좋은 문서

- `README.md`
- `hooks/codex/README.md`
- `hooks/claude-code/README.md`
- `hooks/cursor/README.md`
