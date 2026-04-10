# Current Runtime

## Current Path

1. `web/src/app/page.tsx`가 local shell을 띄운다.
2. `web/src/components/operator-console.tsx`가 operator panel을 제공한다.
3. `api/main.py`가 local health endpoint를 노출한다.
4. `tools/run_worker.py`가 `src/automation/worker.py`를 실행한다.
5. queue/db surface는 `surface_inventory.json`으로 보강한다.

## Canonical Truths

- runtime은 `web`, `api`, `src/automation`, `tools` 네 영역으로 나뉜다.
- inventory surface는 코드 파일이 아니라 curated runtime input으로 취급한다.
- hook, Obsidian, deploy wrapper는 core 외부 integration layer다.

## Related Docs

- `docs/flows/flow_overview.md`
- `docs/flows/runtime/flows/local_console_shell.md`
- `docs/flows/runtime/flows/automation_worker_runtime.md`

## Known Gaps

- persistence schema나 deploy target은 의도적으로 생략했다.

## Verification Sources

- `web/src/app/page.tsx`
- `api/main.py`
- `src/automation/worker.py`
- `tools/run_worker.py`
