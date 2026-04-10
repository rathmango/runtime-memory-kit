# minimal-service-runtime

이 예제는 `runtime-memory-kit`를 mixed service runtime에 맞춰 custom config로 조정하는 최소 fixture다.

- `web/src/app/page.tsx`
- `web/src/components/operator-console.tsx`
- `api/main.py`
- `src/automation/worker.py`
- `tools/run_worker.py`
- `docs/flows/runtime/*`

핵심 포인트:

- `init --preset generic-service`로 뼈대를 만든 뒤 프로젝트에 맞게 scan root를 좁힌다.
- 외부 queue / db 같은 runtime surface는 `surface_inventory.json`으로 추가한다.
- deploy wrapper, Obsidian, operation memory 같은 것은 core가 아니라 integration layer로 둔다.

검증 예시:

```bash
PYTHONPATH=src python3 -m runtime_memory_kit.cli discover --repo-root examples/minimal-service-runtime --mode full --write-inventory
PYTHONPATH=src python3 -m runtime_memory_kit.cli verify --repo-root examples/minimal-service-runtime --mode full
```
