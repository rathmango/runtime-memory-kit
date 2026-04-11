# Primary Flow Before Lab

## Context

- project가 커질수록 admin/debug/lab tooling이 늘어나고, primary user flow가 흐려지기 쉽다.

## Decision

- primary user/operator flow를 먼저 정의하고 hub read-order도 그 flow를 우선한다.
- lab/debug/admin tool은 secondary lane으로 둔다.

## Why

- primary flow가 먼저 고정돼야 product loop와 knowledge read-order가 안정된다.
- 그렇지 않으면 giant scratchpad와 tool-first 탐색이 primary canon을 대체하게 된다.

## Revisit Signals

- 실제 사용자/운영자가 lab/debug surface를 primary보다 더 자주 쓰게 될 때
- project의 핵심 job-to-be-done이 바뀌어 primary surface 자체가 달라질 때
