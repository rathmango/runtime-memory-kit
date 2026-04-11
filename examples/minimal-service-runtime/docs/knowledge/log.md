# Knowledge Log

## [2026-04-11] bootstrap | companion knowledge wiki added to minimal service example

- action: added a separate knowledge layer for operator reasoning
- touched: `runtime_bridge.md`, `current_focus.md`, `areas/operator_loop.md`, `decisions/console_first_triage.md`
- notes: runtime truth stays in `docs/flows/runtime/*`

## [2026-04-11] refresh | rich starter hubs and mixed-agent canon rule aligned

- action: refreshed the example to match the richer starter hub structure and added `single_canon_with_thin_bridges`
- touched: `index.md`, `product/README.md`, `algorithms/README.md`, `decisions/README.md`, `experiments/README.md`, `log.md`
- notes: custom example pages now sit on top of the generic starter instead of replacing it

## [2026-04-11] bootstrap_assess | proposed knowledge root, canon, and primary flow

- proposed_knowledge_root: repo-local `docs/knowledge` (high)
- proposed_top_level_canon: `CLAUDE.md` (high)
- proposed_agent_stack: `claude-first` (high)
- proposed_primary_flow: web surface `web/src/app/page.tsx` -> api entry `api/main.py` -> background worker `src/automation/worker.py` (high)
- see: `bootstrap_assessment.md`
