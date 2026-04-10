# Flow: local console shell

## 목적

- local operator console과 health API의 연결 경로를 설명한다.

## Entry Conditions

- operator가 local shell을 연다.
- local API 프로세스가 떠 있다.

## Canonical Path

1. `web/src/app/page.tsx`가 shell route를 렌더링한다.
2. `web/src/components/operator-console.tsx`가 operator console을 표시한다.
3. `api/main.py`의 `/health`가 local runtime health를 반환한다.

## Reads / Writes / Side Effects

- reads
- `api/main.py`
- writes
- none
- side effects
- local health response

## Related Entities

- `docs/flows/runtime/entities/web/console_shell.md`
- `docs/flows/runtime/entities/api/local_api.md`

## Known Gaps

- auth, session, persistence는 포함하지 않는다.

## Verification Sources

- `web/src/app/page.tsx`
- `web/src/components/operator-console.tsx`
- `api/main.py`
