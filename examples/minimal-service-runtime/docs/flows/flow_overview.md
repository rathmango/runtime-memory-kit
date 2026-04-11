# Flow Overview

## Runtime Memory Entry

- 이 문서는 mixed service runtime example의 root map이다.
- 실제 현재 구조는 `docs/flows/runtime/*`가 정본이다.
- product / operator-loop / experiment reasoning은 optional companion layer인 `docs/knowledge/*`에 둔다.
- companion knowledge wiki는 branch-local current runtime mirror가 아니라 durable reasoning layer다.
- agent read-order는 `docs/agent_overview.md`, `CLAUDE.md`, `AGENTS.md`에서 시작한다.

## Read First

- `docs/agent_overview.md`
- `docs/flows/runtime/index.md`
- `docs/flows/runtime/current_runtime.md`
- `docs/knowledge/index.md`
- `docs/knowledge/runtime_bridge.md`
- `docs/knowledge/current_focus.md`

## Notes

- code/runtime change는 관련 flow/entity/current_runtime를 같이 갱신한다.
- product decision이나 experiment reasoning이 바뀌면 `docs/knowledge/*`를 갱신한다.
- mixed-agent 환경에서는 top-level canon을 하나만 고르고 다른 entry는 thin bridge로 둔다.
- 외부 operation memory나 deploy wrapper는 integration layer에서 관리한다.
