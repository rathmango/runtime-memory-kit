# AGENTS.md

이 문서는 `runtime_memory_kit`를 다른 프로젝트에 이식할 때 agent가 따라야 할 기본 해석 규칙을 요약한다.

## Default Interpretation

- 사용자가 `runtime_memory_kit 적용해줘`, `runtime memory bootstrap 해줘`, `이 레포처럼 붙여줘`, `rmem 세팅해줘`처럼 말하면 adoption request로 해석한다.
- 특별한 트리거워드가 필요한 구조는 아니다. `runtime_memory_kit` 또는 `rmem` 맥락이 보이면 아래 절차를 기본으로 따른다.
- 사용자가 계획만 요청하지 않았다면 실제 scaffold / bootstrap / verify까지 진행한다.

## Adoption Defaults

- preset
  - React + Supabase repo처럼 보이면 `react-supabase`
  - 그 외는 `generic-service`
- agent stack
  - Codex 환경이면 `codex-first`
  - Claude 환경이면 `claude-first`
  - 사용자가 명시한 stack이 있으면 그것을 우선한다.
- knowledge target
  - 명확한 external shared wiki signal이 없으면 repo-local `docs/knowledge`
  - shared wiki signal이 있으면 `rmem knowledge-path --repo-root .` 또는 명시 target 사용
- raw source library
  - 기본값은 optional
  - raw ingest lane까지 원하면 `--with-raw-sources` 또는 `rmem source-init --target raw`

## Canonical CLI

- 문서 기본 표기는 `rmem ...` 이다.
- 필요하면 `python3 -m runtime_memory_kit ...` 또는 프로젝트 wrapper로 치환해도 된다.

```bash
rmem init --target . --preset <preset> --with-knowledge-wiki --with-agent-stack --agent-stack <stack>
rmem bootstrap-assess --repo-root . --target <wiki-root>
rmem discover --mode full --write-inventory
rmem verify --mode full
```

## Final Report

- 최종 보고에는 아래를 포함한다.
  - 추론한 preset / agent stack / knowledge target
  - 생성 또는 갱신된 파일
  - low-confidence question 또는 후속 확인사항

README에 더 자세한 adoption guidance와 CLI 예시가 있다.
