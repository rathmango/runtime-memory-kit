# Experiment Index

## Current Experiments

- `knowledge_wiki_bootstrap.md`
- `agent_stack_bootstrap.md`
- `2026-04-11_queue_first_scope.md`

## Rule

- scoped investigation은 여기 남기고, 반복해서 참조할 결론은 `areas/*`나 `decisions/*`로 승격한다.
- important change/finding slice는 여기의 experiment note를 closeout record로 써도 된다.
- code-affecting experiment면 optional delivery metadata (`delivery_status`, `deployment_status`, `migration_status`, `delivery_updated_at`, `change_paths`, `commits`, `pushes`, `deployments`, `migrations`)를 같이 남겨 local -> commit -> push -> release 상태를 구분한다.
- generic commit / push / deploy / migration wrapper는 보통 `rmem closeout check --paths ...` 와 `rmem closeout mark --paths ...`를 쓴다. `mark --paths`를 쓰면 wrapper가 note path를 직접 몰라도 된다.
- post-success `mark`는 closeout note를 다시 쓰므로 working tree에 note가 modified 상태로 남을 수 있다.
