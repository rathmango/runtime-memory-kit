---
kind: area
status: active
last_confirmed_at: 2026-04-11
sources:
  - repo docs/flows/runtime/current_runtime.md
---

# System Contract

## Purpose

- runtime surface, analysis/model layer, human decision layer 사이에서 어떤 context와 contract가 살아남아야 하는지 정리한다.

## Current Understanding

- runtime docs는 path truth를 설명하지만, 왜 특정 context를 carry-through 해야 하는지는 이 page가 더 잘 설명한다.
- analysis 결과가 다음 layer로 넘어갈 때 identity, priority, provenance, explanation field가 사라지면 replay와 debugging이 어려워진다.

## Durable Rules

- lower layer는 upper context를 지우지 않는다.
- exact field name보다 semantic carrier가 더 중요하다.
- runtime contract가 바뀌면 runtime docs와 이 page를 같이 갱신한다.

## Open Questions

- 현재 프로젝트에서 꼭 살아남아야 하는 carrier는 무엇인가?
- human review/action layer까지 이어져야 하는 provenance는 무엇인가?

## Related Decisions

- `../decisions/repo_runtime_vs_shared_knowledge.md`

## Related Experiments

- `../experiments/knowledge_wiki_bootstrap.md`

## Deep Sources

- flow/entity runtime docs
- schema note
- experiment note
