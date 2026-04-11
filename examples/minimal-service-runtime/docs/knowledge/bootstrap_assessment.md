# Bootstrap Assessment

## Summary

- assessed_at: `2026-04-11T15:39:33`
- target_wiki_root: `docs/knowledge`
- proposed_knowledge_root: repo-local `docs/knowledge` (high)
- proposed_top_level_canon: `CLAUDE.md` (high)
- proposed_agent_stack: `claude-first` (high)
- proposed_primary_flow: web surface `web/src/app/page.tsx` -> api entry `api/main.py` -> background worker `src/automation/worker.py` (high)

## Knowledge Root Recommendation

- knowledge root already exists inside the repo at `docs/knowledge`.
- repo files mention Obsidian. (`README.md`)
- repo files mention a shared wiki. (`docs/agent_overview.md`)
- repo files mention a wiki root. (`docs/agent_overview.md`)

## Top-level Canon Recommendation

- `AGENTS.md` explicitly points to `CLAUDE.md` as the canon.

## Agent Stack Recommendation

- `AGENTS.md` is acting as a bridge to `CLAUDE.md`.

## Primary Flow Proposal

- summary: web surface `web/src/app/page.tsx` -> api entry `api/main.py` -> background worker `src/automation/worker.py`
- evidence: web-like entry `web/src/app/page.tsx`
- evidence: api-like entry `api/main.py`
- evidence: worker-like entry `src/automation/worker.py`

## Candidate Runtime Paths

- primary candidate: `web/src/app/page.tsx`
- primary candidate: `api/main.py`
- primary candidate: `src/automation/worker.py`
- secondary/admin/debug candidate: `none detected yet`

## Questions For User If Needed

- Shared wiki signals were found. If the team wants a shared external root, confirm that path and rerun `rmem bootstrap-assess --target <shared-root>`.

## Recommended Next Steps

- run `rmem discover --mode full --write-inventory`
- run `rmem verify --mode full`
- run `rmem knowledge-verify --target <wiki-root>`
- run `rmem knowledge-lint --target <wiki-root>`
- confirm or override the proposed knowledge root, top-level canon, and primary flow before durable notes drift
