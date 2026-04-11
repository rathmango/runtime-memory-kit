# minimal-service-runtime

이 예제는 `runtime-memory-kit`를 mixed service runtime에 적용했을 때
runtime docs, companion knowledge wiki, agent memory starter가 어떻게 같이 굴러가는지 보여주는 최소 fixture다.

주요 파일:

- `web/src/app/page.tsx`
- `web/src/components/operator-console.tsx`
- `api/main.py`
- `src/automation/worker.py`
- `tools/run_worker.py`
- `docs/flows/runtime/*`
- `docs/knowledge/*`
- `docs/knowledge/bootstrap_assessment.md`
- `raw/*`
- `docs/agent_overview.md`
- `CLAUDE.md`
- `AGENTS.md`

핵심 포인트:

- `init --preset generic-service`로 runtime memory 뼈대를 만든 뒤 프로젝트에 맞게 scan root를 좁힌다.
- `docs/flows/runtime/*`는 branch-local executable truth를 맡는다.
- `docs/knowledge/*`는 product / operator-loop / experiment / decision synthesis를 맡는다.
- `raw/*`는 immutable source input과 attachment provenance lane을 맡는다.
- durable knowledge note는 `status`, `last_confirmed_at`, `sources` metadata를 가진다.
- important experiment/change slice는 `rmem closeout open`으로 기록하고, note 안 delivery metadata로 local / committed / pushed / deployed / migrated 여부를 구분할 수 있다.
- generic wrapper는 `rmem closeout check --paths ...`와 `rmem closeout mark --paths ...`를 쓰는 편이 좋다. wrapper가 note path를 직접 저장하지 않아도 되기 때문이다.
- post-success `mark`는 closeout note를 다시 쓰므로 working tree에 note가 modified 상태로 남을 수 있다.
- `docs/knowledge/bootstrap_assessment.md`는 unknown repo onboarding에서 proposed knowledge root / canon / primary flow를 먼저 고정하는 note다.
- mixed-agent 환경에서는 `single canon + thin bridges`를 기본값으로 두고 runtime required doc 계산은 `rmem gate`에 맡긴다.
- 이 fixture는 claude-first starter를 커밋해 둔 예제이고, codex-first는 `rmem agent-init --stack codex-first`로 같은 원리를 적용할 수 있다.
- 팀원이 각자 다른 clone/branch를 들고 있을 수 있으므로, `docs/knowledge/*`는 current runtime mirror가 아니라 durable reasoning lane으로 본다.
- deploy wrapper, shared Obsidian, operation memory 같은 것은 core가 아니라 integration layer로 둔다.

검증 예시:

```bash
PYTHONPATH=src python3 -m runtime_memory_kit.cli discover --repo-root examples/minimal-service-runtime --mode full --write-inventory
PYTHONPATH=src python3 -m runtime_memory_kit.cli verify --repo-root examples/minimal-service-runtime --mode full
PYTHONPATH=src python3 -m runtime_memory_kit.cli source-init --target /tmp/minimal-service-runtime-raw
PYTHONPATH=src python3 -m runtime_memory_kit.cli bootstrap-assess --repo-root examples/minimal-service-runtime --target docs/knowledge
PYTHONPATH=src python3 -m runtime_memory_kit.cli knowledge-verify --target examples/minimal-service-runtime/docs/knowledge
PYTHONPATH=src python3 -m runtime_memory_kit.cli knowledge-lint --target examples/minimal-service-runtime/docs/knowledge
PYTHONPATH=src python3 -m runtime_memory_kit.cli knowledge-search --target examples/minimal-service-runtime/docs/knowledge --query "console triage"
PYTHONPATH=src python3 -m runtime_memory_kit.cli closeout open --target examples/minimal-service-runtime/docs/knowledge --repo-root examples/minimal-service-runtime --title "Queue closeout" --paths api/main.py
PYTHONPATH=src python3 -m runtime_memory_kit.cli agent-init --target /tmp/minimal-service-runtime-agent --stack claude-first
```
