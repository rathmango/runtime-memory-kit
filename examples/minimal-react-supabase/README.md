# minimal-react-supabase

이 예제는 `runtime-memory-kit`의 최소 동작 경로를 보여 주기 위한 fixture다.

- `src/pages/*`
- `src/components/admin/*`
- `supabase/functions/*`
- `docs/flows/runtime/*`

검증 예시:

```bash
PYTHONPATH=src python3 -m runtime_memory_kit.cli discover --repo-root examples/minimal-react-supabase --mode full --write-inventory
PYTHONPATH=src python3 -m runtime_memory_kit.cli verify --repo-root examples/minimal-react-supabase --mode full
```

