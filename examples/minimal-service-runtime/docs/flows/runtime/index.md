# Runtime Index

## 읽기 순서

1. `docs/flows/flow_overview.md`
2. `docs/flows/runtime/current_runtime.md`
3. `docs/flows/runtime/flows/local_console_shell.md`
4. `docs/flows/runtime/flows/automation_worker_runtime.md`
5. 관련 `entities/*`

## 현재 커버 범위

- local console shell
- local API health surface
- automation worker runtime
- external queue/db inventory surfaces

## 문서 그래프

- root map: `docs/flows/flow_overview.md`
- current truth: `docs/flows/runtime/current_runtime.md`
- flow docs: `docs/flows/runtime/flows/*`
- entity docs: `docs/flows/runtime/entities/*`

## 사용 원칙

- mixed service는 broad preset으로 시작해도 최종 scan root는 좁게 다듬는다.
- deploy wrapper나 operation note는 core runtime docs가 아니라 integration layer에서 다룬다.

## 현재 known gaps

- auth, deploy pipeline, persistence schema는 이 fixture 범위 밖이다.
