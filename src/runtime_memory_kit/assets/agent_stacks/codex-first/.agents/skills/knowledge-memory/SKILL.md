---
name: knowledge-memory
description: Keep durable product, algorithm, experiment, and decision reasoning in the companion knowledge wiki without turning current_focus into a giant note.
---

# Knowledge Memory

product / algorithm / experiment / decision reasoning은 companion knowledge wiki에 누적한다.

## 기본 읽기 순서

1. unknown repo거나 freshly bootstrapped repo면 먼저 `rmem bootstrap-assess --repo-root . --target <wiki-root>`를 실행한다.
2. `bootstrap_assessment.md`가 있으면 먼저 읽는다.
3. `docs/knowledge/index.md` 또는 external knowledge wiki root의 `index.md`
4. `current_focus.md`
5. 관련 hub (`product/*`, `algorithms/*`, `decisions/*`, `experiments/*`)
6. 관련 `areas/*`
7. `runtime_bridge.md`

## 작업 규칙

- `bootstrap_assessment.md`에 low-confidence proposal이나 남은 질문이 있으면 먼저 사용자에게 짧게 확인한다.
- `current_focus.md`는 짧은 dashboard로 유지한다.
- durable reasoning은 `areas/*`, `decisions/*`, `experiments/*`로 승격한다.
- runtime truth는 knowledge wiki에 복사하지 않는다.
- legacy scratchpad가 있으면 `areas/legacy_deep_notes.md`에 migration map을 만든다.
- 구조 확인은 `rmem knowledge-verify --target <wiki-root>`, 운영 lint는 `rmem knowledge-lint --target <wiki-root>`를 사용한다.
