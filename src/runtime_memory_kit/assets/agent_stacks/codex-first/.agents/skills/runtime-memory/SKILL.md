---
name: runtime-memory
description: Keep runtime-affecting changes in sync with docs/flows/runtime and use rmem gate instead of re-hardcoding required-doc logic.
---

# Runtime Memory

서비스 runtime을 바꾸는 작업은 repo `docs/flows/runtime/*`를 canonical memory로 유지한다.

## 기본 읽기 순서

1. `docs/flows/flow_overview.md`
2. `docs/flows/runtime/current_runtime.md`
3. 영향받는 `docs/flows/runtime/flows/*`
4. 영향받는 `docs/flows/runtime/entities/*`
5. `docs/knowledge/index.md` 또는 external knowledge wiki root의 `index.md`
6. `docs/knowledge/current_focus.md` 또는 external knowledge wiki root의 `current_focus.md`

## 작업 규칙

- runtime-affecting change를 만들면 코드와 같은 작업 묶음에서 관련 runtime docs를 갱신한다.
- 어떤 runtime doc이 필요한지는 `rmem gate --paths <changed-paths...>`로 확인한다.
- 큰 변경 뒤에는 `rmem discover --mode full --write-inventory`, `rmem verify --mode full`을 실행한다.
- runtime effect가 있는 product/algorithm 작업이면 knowledge wiki도 같이 갱신한다.
