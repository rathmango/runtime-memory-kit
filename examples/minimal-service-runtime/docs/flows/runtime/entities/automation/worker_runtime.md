# Entity: worker runtime

## Entity Type

- worker_runtime

## Role

worker reconcile path의 최소 실행 단위를 나타낸다.

## Upstream

- `tools/run_worker.py`

## Downstream

- queue/db surface

## Reads

- worker module code
- inventory queue/db surface

## Writes

- none

## Emits / Side Effects

- runtime reconcile action

## Canonical Notes

- integration layer가 deploy/operation memory를 관리하더라도 worker runtime truth는 여기 남긴다.

## Known Gaps

- real queue ack/write는 fixture 범위 밖이다.

## Verification Sources

- `src/automation/worker.py`
- `tools/run_worker.py`
- `docs/flows/runtime/surface_inventory.json`
