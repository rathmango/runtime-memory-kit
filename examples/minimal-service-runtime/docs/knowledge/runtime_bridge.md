# Runtime Bridge

## Repo Runtime Truth

- 현재 clone/branch에서 실제로 실행되는 path, flow, entity truth는 repo `docs/flows/runtime/*`에 둔다.
- companion knowledge wiki는 그 위에서 왜 이렇게 이해하는지, 무엇을 배웠는지, 다음에 무엇을 봐야 하는지를 축적하는 레이어다.

## Read Order If You Have This Local Clone

1. `../agent_overview.md`
2. `../flows/flow_overview.md`
3. `../flows/runtime/current_runtime.md`
4. `index.md`
5. `current_focus.md`

## If Multiple Teammates Have Local Clones

- 팀원이 각자 다른 clone/branch에서 작업하면 branch-local current runtime truth가 동시에 여러 개 생길 수 있다.
- 그 순간 shared wiki나 external wiki root는 current runtime의 single source가 될 수 없다.
- 따라서 branch-local current behavior는 각 clone 안의 runtime docs를 기준으로 읽는다.

## When A Shared Wiki Root Makes Sense

- clone 없이도 product, algorithm, experiment, decision을 팀이 같이 읽어야 할 때
- cross-project visibility가 중요한 팀 shared vault를 운용할 때
- 다음 세션의 LLM이나 다른 사람이 durable synthesis를 바로 읽어야 할 때

## If You Use An External Shared Wiki Root

- shared vault 안에는 실제 markdown 파일이 있어야 cross-project visibility가 생긴다.
- repo 로컬 절대경로를 가리키는 bridge note만으로는 다른 팀원이 상세 page를 읽을 수 없다.
- external wiki root를 쓰더라도 branch-local current runtime truth는 여전히 각 clone의 repo runtime docs가 맡는다.

## Optional Published Snapshot

- clone 없이도 합의된 기준 상태를 보고 싶다면 `main` 같은 기준 브랜치에서 published snapshot note를 별도로 둘 수 있다.
- published snapshot은 baseline 공유용이지, 모든 working tree를 자동 mirror하는 장치는 아니다.
