---
kind: decision
status: active
last_confirmed_at: 2026-04-11
sources:
  - runtime_bridge.md
  - repo docs/flows/runtime/current_runtime.md
---

# Repo Runtime Vs Shared Knowledge

## Context

- runtime docs와 companion knowledge wiki를 같이 쓰면, 무엇을 어디에 둘지 섞이기 쉽다.
- 여러 clone/branch가 동시에 열릴 수 있는 팀에서는 이 구분이 특히 중요하다.

## Decision

- current executable truth는 repo runtime docs가 맡는다.
- companion knowledge wiki는 durable product / algorithm / experiment / decision synthesis를 맡는다.
- clone 없이 baseline을 보여줘야 하면 chosen branch snapshot을 별도로 publish한다.

## Why

- branch-local current runtime은 wiki가 single source가 될 수 없다.
- 반대로 durable synthesis는 shared markdown로 읽혀야 다음 세션과 다른 팀원이 바로 이어받을 수 있다.

## Revisit Signals

- team workflow가 single-branch publish 중심으로 바뀔 때
- repo runtime docs와 wiki 사이의 drift가 자주 발생할 때
- baseline snapshot 자동화가 필요해질 때
