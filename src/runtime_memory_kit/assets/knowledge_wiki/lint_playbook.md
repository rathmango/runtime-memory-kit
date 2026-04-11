# Lint Playbook

## Goal

- wiki가 커질수록 생기는 drift, orphan page, stale decision을 주기적으로 정리한다.
- 특히 `current_focus.md`가 giant scratchpad로 무너지지 않게 유지한다.

## What To Check

- 같은 주제에 대해 서로 다른 page가 모순된 결론을 말하는지
- hub read-order가 현재 중요한 page를 가리키고 있는지
- `experiments/*`에서 나온 promoted rule이 `areas/*`나 `decisions/*`에 반영됐는지
- `decisions/*`가 revisit signal 없이 굳어 있는지
- durable note의 `status`, `last_confirmed_at`, `sources`, `superseded_by` metadata가 맞는지
- important experiment closeout note의 `delivery_status`, `deployment_status`, `migration_status`, `change_paths`, `commits/pushes/deployments/migrations` metadata가 말이 되는지
- 오래 confirm되지 않은 active note가 없는지
- superseded note를 active canon이 계속 가리키고 있지 않은지
- `index.md`에 중요한 page가 빠져 있지 않은지
- `current_focus.md`의 질문이 오래됐는데 관련 area가 업데이트되지 않았는지
- branch-local current runtime truth가 knowledge wiki에 중복 복사되고 있지 않은지
- legacy scratchpad가 primary write target처럼 다시 쓰이고 있지 않은지
- `runtime-memory.config.json` 의 `knowledge.legacy_roots`에 등록된 archive note가 있으면, 각 note 상단에 `Legacy archive` / `Read first` / `Current canon link` / `Do not append here` header가 있는지
- 같은 archive note의 `Current canon link`가 현재 knowledge root 안 canon note를 실제로 가리키는지
- raw inbox가 오래 방치되지 않았는지

## Suggested Cadence

- batch ingest 후
- 큰 planning session 전
- release/review 전
- `rmem knowledge-verify --target <wiki-root>` 후
- `rmem knowledge-lint --target <wiki-root>`를 돌린 직후
- legacy root를 임시로 좁혀 보고 싶으면 `rmem knowledge-lint --target <wiki-root> --legacy-root <path> --legacy-root <path>`처럼 CLI override를 사용한다.

## Output

- 필요한 page를 수정하고 `log.md`에 lint pass 결과를 짧게 남긴다.
- 필요하면 `rmem knowledge-search --target <wiki-root> --query "<topic>"`로 관련 active note를 먼저 찾는다.
