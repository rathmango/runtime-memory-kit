# Flow: automation worker runtime

## 목적

- worker entrypoint, worker module, external queue/db surface의 연결을 설명한다.

## Entry Conditions

- `tools/run_worker.py`를 실행한다.
- queue/db inventory surface가 정의되어 있다.

## Canonical Path

1. `tools/run_worker.py`가 worker module을 import 한다.
2. `src/automation/worker.py`가 reconcile path를 실행한다.
3. queue/db surface는 `surface_inventory.json`에서 runtime input으로 보강한다.

## Reads / Writes / Side Effects

- reads
- `src/automation/worker.py`
- `docs/flows/runtime/surface_inventory.json`
- writes
- none
- side effects
- external queue/db interaction을 가정한다

## Related Entities

- `docs/flows/runtime/entities/automation/worker_runtime.md`

## Known Gaps

- 실제 broker call이나 scheduler는 fixture 범위 밖이다.

## Verification Sources

- `src/automation/worker.py`
- `tools/run_worker.py`
- `docs/flows/runtime/surface_inventory.json`
